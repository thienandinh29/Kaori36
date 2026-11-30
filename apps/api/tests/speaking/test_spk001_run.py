"""Step 5.6: the one-command pipeline (corpus, conversion, extraction) on a made-up corpus."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.speaking.spk001 import corpus, extract, manifest, pipeline
from app.speaking.spk001.__main__ import main
from app.speaking.transcribe import Unavailable
from tests.pronunciation.test_recordings import speech_like
from tests.speaking.test_spk001 import WORDS, lines, make, scripted, write_manifest
from tests.speaking.test_spk001_corpus import make_corpus

INFO = {"model": "m", "revision": "r", "threads": 8}
FIXED = datetime(2026, 11, 30, 3, 0, tzinfo=UTC)


def options(tmp: Path, **over: Any) -> tuple[pipeline.Options, Path]:
    root, private = make_corpus(tmp)
    out = private / "spk-001"
    opts = pipeline.Options(
        root=root, out=out, private=private, asr_url="http://asr", no_language=True, **over
    )
    return opts, out


def convert(flac: Path, wav: Path) -> None:
    wav.parent.mkdir(parents=True, exist_ok=True)
    wav.write_bytes(speech_like())


def go(opts: pipeline.Options, calls: list[bytes] | None = None, **kw: Any) -> dict[str, Any]:
    import spacy

    nlp = spacy.load("en_core_web_sm")
    return pipeline.run(
        opts,
        lambda: (nlp, None),
        scripted(calls),
        info=kw.pop("info", lambda _: INFO),
        convert=convert,
        log=lambda _: None,
        now=lambda: FIXED,
        **kw,
    )


def test_a_run_converts_extracts_and_records_how_it_was_made(tmp_path: Path) -> None:
    opts, out = options(tmp_path)
    entry = go(opts)
    assert entry["adapter"]["recordings"] == 20 and entry["adapter"]["converted"] == 20
    assert entry["extract"] == {"done": 20, "failed": 0, "skipped": 0}
    assert len(lines(out / "features.jsonl")) == 20
    [recorded] = lines(out / pipeline.RUNS)
    assert recorded["recogniser"] == INFO and recorded["manifest"]["recordings"] == 20
    assert len(recorded["manifest"]["sha256"]) == 64 and recorded["started"].startswith(
        "2026-11-30"
    )
    text = (out / pipeline.RUNS).read_text(encoding="utf-8")
    assert "XX000A" not in text and "live" not in text  # no id, no transcript in the record
    assert (
        pipeline.describe(entry) == "finished: 20 done, 0 failed, 0 already done of 20 recordings"
    )


def test_running_again_redoes_nothing_and_adds_a_record(tmp_path: Path) -> None:
    opts, out = options(tmp_path)
    calls: list[bytes] = []
    go(opts, calls)
    again = go(opts, calls)
    assert again["adapter"]["converted"] == 0 and len(calls) == 20  # no audio sent twice
    assert again["extract"] == {"done": 0, "failed": 0, "skipped": 20}
    assert len(lines(out / pipeline.RUNS)) == 2


def test_a_limit_stops_between_recordings_and_the_next_run_finishes(tmp_path: Path) -> None:
    opts, out = options(tmp_path, limit=7)
    first = go(opts)
    assert first["extract"] == {"done": 7, "failed": 0, "skipped": 0, "stopped": 1}
    assert pipeline.describe(first).startswith("stopped early")
    opts.limit = 0
    rest = go(opts)
    assert rest["extract"] == {"done": 13, "failed": 0, "skipped": 7}
    assert len(lines(out / "features.jsonl")) == 20


def test_extract_stops_once_a_deadline_has_passed(tmp_path: Path) -> None:
    items = manifest.load(write_manifest(tmp_path, make(tmp_path, n=5)))
    now = [0.0]

    def slow(_: bytes) -> dict[str, Any]:
        now[0] += 100.0  # each recording takes 100 s of the fake clock
        return WORDS

    out = tmp_path / "f.jsonl"
    counts = extract.run(items, out, slow, None, None, clock=lambda: now[0], stop_at=150.0)
    assert counts == {"done": 2, "failed": 0, "skipped": 0, "stopped": 1}
    assert extract.done_ids(out) == {"r0", "r1"}


def test_a_service_that_is_not_ready_stops_the_run_before_any_work(tmp_path: Path) -> None:
    opts, out = options(tmp_path)

    def down(_: str) -> dict[str, Any]:
        raise Unavailable("refused")

    with pytest.raises(Unavailable):
        go(opts, info=down)
    assert not (out / "wav").exists() and not (out / pipeline.RUNS).exists()


def test_a_service_that_drops_mid_run_is_recorded_and_the_work_is_kept(tmp_path: Path) -> None:
    import spacy

    opts, out = options(tmp_path)
    nlp = spacy.load("en_core_web_sm")
    n = 0

    def flaky(_: bytes) -> dict[str, Any]:
        nonlocal n
        n += 1
        if n == 4:
            raise Unavailable("down")
        return WORDS

    with pytest.raises(Unavailable):
        pipeline.run(
            opts, lambda: (nlp, None), flaky, info=lambda _: INFO, convert=convert, log=print
        )
    [recorded] = lines(out / pipeline.RUNS)
    assert recorded["unavailable"] == "down" and "extract" not in recorded
    assert len(lines(out / "features.jsonl")) == 3  # what finished is there for the next run


def test_service_info_reads_health_and_names_every_way_it_can_fail() -> None:
    def handler(answer: httpx.Response) -> httpx.MockTransport:
        return httpx.MockTransport(lambda request: answer)

    ok = httpx.Response(200, json={"ready": True, "info": INFO})
    assert pipeline.service_info("http://asr/", handler(ok)) == INFO
    bare = httpx.Response(200, json={"ready": True})
    assert pipeline.service_info("http://asr", handler(bare)) == {}  # an older service
    with pytest.raises(Unavailable, match="503"):
        pipeline.service_info("http://asr", handler(httpx.Response(503, text="loading")))
    with pytest.raises(Unavailable, match="not ready"):
        pipeline.service_info("http://asr", handler(httpx.Response(200, json={"ready": False})))

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(Unavailable, match="ConnectError"):
        pipeline.service_info("http://asr", httpx.MockTransport(refuse))


def test_the_command_needs_a_service_and_reports_one_that_is_down(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    unreachable = "http://127.0.0.1:9"  # nothing listens on the discard port
    assert main(["run", str(tmp_path), "--out", str(tmp_path / "o"), "--asr-url", unreachable]) == 3
    assert "unavailable" in capsys.readouterr().err
    assert corpus.MANIFEST not in {p.name for p in (tmp_path / "o").glob("*")}


def test_a_broken_setup_is_refused_with_a_clear_message(tmp_path: Path) -> None:
    opts, _ = options(tmp_path)
    (opts.private / "spk-001" / "LICENCE.txt").write_text("", encoding="utf-8")
    with pytest.raises(manifest.ManifestError, match="licence note"):
        go(opts)
