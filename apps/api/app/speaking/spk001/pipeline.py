"""`python -m app.speaking.spk001 run`: the corpus to feature rows in one resumable command.

It chains what the other commands do (the adapter, the manifest checks, the extraction), so the
owner starts it once, for example before bed, and starts it again after any stop. Each step skips
what is already done: a WAV that exists is not converted again and a finished id is not extracted
again. Before it starts it asks the recogniser for its own settings (`/health`), and when it ends
it appends one line to `runs.jsonl` (git-ignored, under `data/private/spk-001/`) with the settings,
the counts, the manifest's hash and the code's commit, so a result can be traced to how it was made.
Counts and settings only: never an id, a score or a transcript, here or in the record.
"""

import hashlib
import json
import platform
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from app.speaking.spk001 import corpus, extract, manifest
from app.speaking.transcribe import Transcribe, Unavailable

RUNS = "runs.jsonl"


@dataclass
class Options:
    root: Path
    out: Path  # the private spk-001 folder: manifest, WAVs, features and the run record
    private: Path
    asr_url: str
    splits: list[str] = field(default_factory=lambda: ["dev", "eval"])
    submissions: int = 0
    no_language: bool = False
    limit: int = 0
    hours: float = 0.0


def service_info(url: str, transport: httpx.BaseTransport | None = None) -> dict[str, Any]:
    """The recogniser's `/health` answer (its `info` is what it runs with); `Unavailable` if it
    does not answer ready."""
    try:
        with httpx.Client(timeout=15.0, transport=transport) as client:
            r = client.get(url.rstrip("/") + "/health")
    except httpx.HTTPError as exc:
        raise Unavailable(f"{type(exc).__name__}: {exc}") from None
    if r.status_code != 200:
        raise Unavailable(f"the service answered {r.status_code}: {r.text[:200]}")
    body = r.json()
    if not isinstance(body, dict) or not body.get("ready"):
        raise Unavailable("the service is not ready")
    info = body.get("info")
    return info if isinstance(info, dict) else {}


def commit_of(repo: Path) -> str | None:
    try:
        done = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() or None


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(out: Path, entry: dict[str, Any]) -> None:
    with (out / RUNS).open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run(
    opts: Options,
    prepare: Callable[[], tuple[Any, Any]],
    transcribe: Transcribe,
    info: Callable[[str], dict[str, Any]] = service_info,
    convert: corpus.Convert | None = corpus.ffmpeg_convert,
    repo: Path | None = None,
    log: Callable[[str], None] = print,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> dict[str, Any]:
    """The whole pipeline. `prepare` builds the language tools (slow to load, so it runs after the
    cheap checks) and returns `(nlp, language)`. Raises `manifest.ManifestError` for a broken
    setup and `Unavailable` when the recogniser is down; the work done is kept either way."""
    settings = info(opts.asr_url)  # fail early, before any conversion
    log(f"recogniser ready: {settings or 'no settings reported'}")
    started = now()
    counts = corpus.build(
        opts.root, opts.out, opts.private, opts.splits, opts.submissions, convert, log
    )
    log(f"manifest: {counts}")
    path = opts.out / corpus.MANIFEST
    items = manifest.load(path)
    features = opts.out / "features.jsonl"
    manifest.guard(items, features, opts.private)
    nlp, language = prepare()
    stop_at = clock() + opts.hours * 3600 if opts.hours > 0 else None
    entry: dict[str, Any] = {
        "started": started.isoformat(timespec="seconds"),
        "splits": opts.splits,
        "submissions": opts.submissions,
        "language": not opts.no_language,
        "limit": opts.limit,
        "hours": opts.hours,
        "recogniser": settings,
        "manifest": {"recordings": len(items), "sha256": sha256_of(path)},
        "adapter": counts,
        "code": {"commit": commit_of(repo) if repo else None, "python": platform.python_version()},
    }
    try:
        result = extract.run(
            items,
            features,
            transcribe,
            nlp,
            language,
            log,
            clock,
            limit=opts.limit,
            stop_at=stop_at,
        )
    except Unavailable as exc:
        entry |= {"ended": now().isoformat(timespec="seconds"), "unavailable": str(exc)}
        record(opts.out, entry)
        raise
    entry |= {"ended": now().isoformat(timespec="seconds"), "extract": result}
    record(opts.out, entry)
    return entry


def describe(entry: dict[str, Any]) -> str:
    res = entry["extract"]
    state = "stopped early (run again to continue)" if res.get("stopped") else "finished"
    return (
        f"{state}: {res['done']} done, {res['failed']} failed, {res['skipped']} already done "
        f"of {entry['manifest']['recordings']} recordings"
    )
