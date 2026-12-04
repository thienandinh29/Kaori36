"""Use the local phone service on a confirmed synthetic mock and planted sound pairs."""

import argparse
import importlib.util
import io
import json
import re
import runpy
import sys
import wave
from collections.abc import Callable
from functools import partial
from pathlib import Path
from time import perf_counter
from typing import Any

import psycopg
from app.config import get_settings
from app.pronunciation.analysis import service_score
from app.pronunciation.canonical import phone_set
from app.speaking.wer import words
from app.vocabulary.importer import espeak_ipa
from psycopg.conninfo import make_conninfo

PAIRS = [("three", "tree"), ("sheep", "ship"), ("thin", "tin")]
SPELLINGS = {
    "favourite": "favorite",
    "neighbourhood": "neighborhood",
    "centre": "center",
    "harbour": "harbor",
    "travelled": "traveled",
    "travelling": "traveling",
}


def emit(value: object) -> None:
    print(json.dumps(value), flush=True)


def normalized(text: str) -> list[str]:
    return [SPELLINGS.get(token, token) for token in words(text.replace("|", " "))]


def duration(audio: bytes) -> float:
    with wave.open(io.BytesIO(audio)) as wav:
        return wav.getnframes() / wav.getframerate()


def pairs(audio_dir: Path, analyse: Callable[..., dict[str, int]], *ports: Any) -> None:
    for expected, substituted in PAIRS:
        result: dict[str, object] = {"expected": expected, "substitution": substituted}
        for label, spoken in (("control", expected), ("planted", substituted)):
            audio = (audio_dir / f"{expected}-{spoken}.wav").read_bytes()
            transcript = {
                "words": [{"word": expected, "start": 0.0, "end": duration(audio)}]
            }
            start = perf_counter()
            try:
                stats = analyse(audio, transcript, *ports)
                mean = (
                    round(stats["sum"] / stats["phones"], 2)
                    if stats["phones"]
                    else None
                )
                result[label] = {"mean": mean, "phones": stats["phones"]}
            except (OSError, ValueError) as exc:
                result[label] = {"error": type(exc).__name__}
            result[f"{label}_ms"] = round(1000 * (perf_counter() - start))
            emit({"pair": expected, "take": label, "elapsed_ms": result[f"{label}_ms"]})
        emit(result)


def full_mock(
    url: str,
    references: dict[str, str],
    migration: Path,
    module: dict[str, Any],
    *ports: Any,
) -> None:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "select t.id from speaking_tests t join learners l on l.id=t.learner_id "
            "where l.display_name='Synthetic mock' and t.finished_at is not null"
        ).fetchall()
        if len(row) != 1:
            raise SystemExit(
                "Expected one finished synthetic mock in the isolated database."
            )
        sitting = row[0][0]
        records = conn.execute(
            "select id,question_id,transcript,seconds,audio is not null,quality->'problems' "
            "from speaking_answers where sitting_id=%s order by recorded_at,id",
            (sitting,),
        ).fetchall()
        if (
            not len(records) == len(references) == 18
            or {r[1] for r in records} != references.keys()
        ):
            raise SystemExit("Expected every authored answer from the synthetic mock.")
        exists = conn.execute(
            "select exists(select from information_schema.columns where table_name='speaking_answers' "
            "and column_name='pronunciation_trial_status')"
        ).fetchone()
        if not exists or not exists[0]:
            conn.execute(migration.read_text(encoding="utf-8"))
        confirmed = [
            (key, name, seconds)
            for key, name, t, seconds, audio, problems in records
            if audio
            and not problems
            and t
            and normalized(t["text"]) == normalized(references[name])
        ]
        conn.execute(
            "update speaking_answers set pronunciation_trial_status='queued' where id=any(%s)",
            ([key for key, _, _ in confirmed],),
        )
    emit(
        {
            "scoring_confirmed": [name for _, name, _ in confirmed],
            "recorded": len(records),
        }
    )
    start_total = perf_counter()
    for key, name, seconds in confirmed:
        start = perf_counter()
        if not module["process_next"](url, *ports):
            raise RuntimeError("A confirmed recording disappeared from the queue.")
        with psycopg.connect(url) as conn:
            state = conn.execute(
                "select pronunciation_trial_status,pronunciation_trial_result "
                "from speaking_answers where id=%s",
                (key,),
            ).fetchone()
        emit(
            {
                "answer": name,
                "audio_seconds": seconds,
                "pronunciation_ms": round(1000 * (perf_counter() - start)),
                "result": state,
            }
        )
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "select id,pronunciation_trial_status,false,"
            "jsonb_array_length(coalesce(transcript->'words','[]')),pronunciation_trial_result "
            "from speaking_answers where sitting_id=%s",
            (sitting,),
        ).fetchall()
    outcome = module["summary"](rows, True)
    outcome.pop("answers")
    emit(
        {
            "full_mock": outcome,
            "elapsed_ms": round(1000 * (perf_counter() - start_total)),
        }
    )


def repeat_feedback(fixture: Path, audio: Path, feedback_file: Path) -> None:
    """Use the earlier full-mock harness with the checked-out feedback filter."""
    name = "app.speaking.feedback"
    spec = importlib.util.spec_from_file_location(name, feedback_file)
    assert spec is not None and spec.loader is not None
    feedback = importlib.util.module_from_spec(spec)
    sys.modules[name] = feedback
    spec.loader.exec_module(feedback)
    from unittest.mock import patch

    from app.speaking import transcribe

    service = transcribe.service_transcribe

    def measured_service(*args: Any, **kwargs: Any) -> Any:
        recognise = service(*args, **kwargs)

        def measured(wav: bytes) -> dict[str, Any]:
            start = perf_counter()
            result = recognise(wav)
            emit({"asr_ms": round(1000 * (perf_counter() - start))})
            return result

        return measured

    with (
        patch.object(transcribe, "service_transcribe", measured_service),
        patch.object(sys, "argv", [str(fixture), str(audio)]),
    ):
        runpy.run_path(str(fixture), run_name="__main__")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-script", type=Path, required=True)
    parser.add_argument("--audio-dir", type=Path)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--pronunciation-file", type=Path)
    parser.add_argument("--database")
    parser.add_argument("--migration", type=Path)
    parser.add_argument("--repeat-with-feedback", type=Path)
    args = parser.parse_args()
    if args.repeat_with_feedback:
        if not args.audio_dir:
            parser.error("--repeat-with-feedback requires --audio-dir")
        repeat_feedback(args.fixture_script, args.audio_dir, args.repeat_with_feedback)
        return
    fixture = runpy.run_path(str(args.fixture_script))
    if args.render:
        if not args.audio_dir:
            parser.error("--render requires --audio-dir")
        args.audio_dir.mkdir(parents=True, exist_ok=True)
        for intended, replacement in PAIRS:
            for spoken in (intended, replacement):
                name = f"{intended}-{spoken}"
                (args.audio_dir / f"{name}.wav").write_bytes(
                    fixture["render_answer"](args.audio_dir, name, spoken)
                )
        return
    if not args.pronunciation_file:
        parser.error("--pronunciation-file is required for measurement")
    module = runpy.run_path(str(args.pronunciation_file))
    settings = get_settings()
    ports = (
        partial(espeak_ipa, settings.tts_url),
        service_score(settings.pronunciation_url),
        phone_set(settings.pronunciation_dir / "model-phones.txt"),
    )
    if args.database:
        if (
            not re.fullmatch(r"speaking_sim_[a-f0-9]{32}", args.database)
            or not args.migration
        ):
            parser.error(
                "Use an isolated speaking_sim database and supply migration 0058."
            )
        full_mock(
            make_conninfo(settings.database_url, dbname=args.database),
            fixture["ANSWERS"],
            args.migration,
            module,
            *ports,
        )
    elif args.audio_dir:
        pairs(args.audio_dir, module["analyse"], *ports)
    else:
        parser.error("Choose the paired audio directory or the synthetic database.")


if __name__ == "__main__":
    main()
