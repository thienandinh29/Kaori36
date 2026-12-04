"""Time local transcript and pronunciation processing on a saved synthetic mock."""

import argparse
import io
import json
import runpy
import wave
from functools import partial
from pathlib import Path
from time import perf_counter
from typing import Any

from app.config import get_settings
from app.pronunciation.analysis import service_score
from app.pronunciation.canonical import phone_set
from app.speaking.transcribe import Refused, Unavailable, service_transcribe, stored
from app.speaking.wer import words
from app.vocabulary.importer import espeak_ipa

REFERENCES = {
    "p1-1-3": "I would add a larger window to the kitchen so that it gets more light.",
    "p2-closing": (
        "I take the train once or twice a month. It gives me time to read by the window. "
        "I tend to drive when I am carrying heavy bags, but on shorter trips the train is easier. "
        "It is usually cheaper if I book a few days ahead, and I can arrive in the centre of town "
        "without looking for somewhere to park."
    ),
    "p3-2": "People can compare fares online now, so it is easier to plan a trip independently.",
    "p3-5": "I expect more people to travel by rail if tickets become easier to book.",
}
LONG = "p2-closing-x2"


def duplicate(audio: bytes) -> bytes:
    output = io.BytesIO()
    with wave.open(io.BytesIO(audio)) as source, wave.open(output, "wb") as target:
        target.setparams(source.getparams())
        samples = source.readframes(source.getnframes())
        silence = bytes(
            source.getframerate() * source.getsampwidth() * source.getnchannels() // 2
        )
        target.writeframes(samples + silence + samples)
    return output.getvalue()


def milliseconds(start: float) -> int:
    return round((perf_counter() - start) * 1000)


def emit(value: object) -> None:
    print(json.dumps(value), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio_dir", type=Path)
    parser.add_argument("--pronunciation-file", type=Path)
    parser.add_argument(
        "--answer",
        action="append",
        help="Time only the named answer; repeat to select more.",
    )
    args = parser.parse_args()
    if args.pronunciation_file:
        analyse = runpy.run_path(str(args.pronunciation_file))["analyse"]
    else:
        from app.speaking.pronunciation_trial import analyse

    settings = get_settings()
    if not all((settings.asr_url, settings.tts_url, settings.pronunciation_url)):
        raise SystemExit(
            "The worker needs local Whisper, the phonemiser and the phone recogniser."
        )
    transcribe = service_transcribe(settings.asr_url, timeout=180)
    phonemize = partial(espeak_ipa, settings.tts_url)
    score = service_score(settings.pronunciation_url)
    vocabulary = phone_set(settings.pronunciation_dir / "model-phones.txt")
    samples = {p.stem: p.read_bytes() for p in sorted(args.audio_dir.glob("*.wav"))}
    if not set(REFERENCES) <= samples.keys() or len(samples) != 18:
        raise SystemExit("Expected the 18 WAV files from the synthetic t01 mock.")
    samples[LONG] = duplicate(samples["p2-closing"])
    references = {**REFERENCES, LONG: " ".join([REFERENCES["p2-closing"]] * 2)}
    order = dict.fromkeys([*references, *samples])
    selection = dict.fromkeys(args.answer or order)
    if not selection.keys() <= order.keys():
        parser.error("An answer ID was not found in the synthetic mock.")
    for name in selection:
        audio = samples[name]
        with wave.open(io.BytesIO(audio)) as source:
            duration = source.getnframes() / source.getframerate()
        row: dict[str, Any] = {"answer": name, "audio_seconds": round(duration, 2)}
        start = perf_counter()
        try:
            transcript = stored(transcribe(audio))
        except (Refused, Unavailable) as exc:
            row.update(
                asr_ms=milliseconds(start), transcription_error=type(exc).__name__
            )
            emit(row)
            continue
        row.update(
            asr_ms=milliseconds(start), transcript_words=len(transcript["words"])
        )
        emit(row)
        if name not in references:
            continue
        if words(transcript["text"].replace("center", "centre")) != words(
            references[name]
        ):
            emit(
                {
                    "answer": name,
                    "pronunciation_not_run": "transcript_did_not_match_fixture",
                }
            )
            continue
        calls: list[int] = []

        def timed_score(
            wav: bytes, phones: list[str], timings: list[int] = calls
        ) -> dict[str, Any]:
            began = perf_counter()
            try:
                return score(wav, phones)
            finally:
                timings.append(milliseconds(began))

        start = perf_counter()
        try:
            report = analyse(audio, transcript, phonemize, timed_score, vocabulary)
        except (OSError, ValueError) as exc:
            emit(
                {
                    "answer": name,
                    "pronunciation_ms": milliseconds(start),
                    "phone_calls_ms": calls,
                    "pronunciation_error": type(exc).__name__,
                }
            )
        else:
            emit(
                {
                    "answer": name,
                    "pronunciation_ms": milliseconds(start),
                    "phone_calls_ms": calls,
                    "aligned_words": report["words"],
                    "aligned_phones": report["phones"],
                }
            )


if __name__ == "__main__":
    main()
