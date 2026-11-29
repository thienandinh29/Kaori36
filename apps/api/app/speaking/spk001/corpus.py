"""Step 5.6 T3: the Speak & Improve Corpus 2025 adapter, from the corpus's own lists to a manifest.

Read from the layout the owner sent on 29 Nov 2026 (names and counts only; no row was seen):
- `reference-materials/flists.flac/{split}-sla-{part}.tsv`: one row per recording, `id<TAB>path`,
  the path relative to the corpus root (`data/flac/{split}/NN/{id}.flac`), no header;
- `reference-materials/sla-marks/`: one file per split and part, one row per **submission**,
  `submission<TAB>score`, no header; a recording's submission is the first two dash-separated parts
  of its id (`SI114J-00011-P10005` belongs to `SI114J-00011`);
- parts P1, P3, P4 and P5 (no read-aloud part); `overall` is the mean of the four, one per
  submission.

What it writes, all under git-ignored `data/private/`: a manifest (`corpus-manifest.csv`, one row
per recording, `source=corpus`, `speaker` empty because the corpus has no speaker id, `test` the
submission, `part`, `score` the human mark of that submission's part, passed through untouched),
the overall marks per submission (`corpus-overall.csv`), and the audio converted to 16 kHz mono WAV
(the extractor reads WAV). It refuses to start without the owner's licence note, and it never
prints an id, a score or a transcript: only counts.
"""

import csv
import shutil
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from app.speaking.spk001.manifest import SPLITS, ManifestError

PARTS = ("P1", "P3", "P4", "P5")
LISTS = Path("reference-materials") / "flists.flac"
MARKS = Path("reference-materials") / "sla-marks"
MANIFEST = "corpus-manifest.csv"
OVERALL = "corpus-overall.csv"
COLUMNS = ("id", "audio", "source", "speaker", "split", "test", "part", "score")

Convert = Callable[[Path, Path], None]


@dataclass(frozen=True)
class Recording:
    id: str
    flac: Path
    split: str
    part: str
    submission: str
    score: float


def submission_of(recording_id: str) -> str:
    """`SI114J-00011-P10005` -> `SI114J-00011`; an id without three parts is refused."""
    bits = recording_id.split("-")
    if len(bits) < 3 or not all(bits[:3]):
        raise ManifestError("a recording id does not have the corpus's three parts")
    return f"{bits[0]}-{bits[1]}"


def marks_file(root: Path, split: str, part: str) -> Path:
    """The one mark file for this split and part. The exact names were not sent, so the file is
    found by name: it starts with the split, contains the part and is not the dev subset's."""
    folder = root / MARKS
    want = part if part != "overall" else "overall"
    found = [
        f
        for f in sorted(folder.glob("*.tsv"))
        if f.name.startswith(f"{split}-")
        and not f.name.startswith(f"{split}-subset")
        and f.stem.endswith(want)
    ]
    if len(found) != 1:
        names = ", ".join(f.name for f in found) or "none"
        raise ManifestError(f"expected one mark file for {split} {part} in {folder}, found {names}")
    return found[0]


def _rows(path: Path) -> Iterable[tuple[str, str]]:
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, start=1):
            line = line.rstrip("\n").rstrip("\r")
            if not line.strip():
                continue
            fields = line.split("\t")
            if len(fields) != 2:
                raise ManifestError(f"{path.name} line {n}: expected 2 tab-separated fields")
            yield fields[0].strip(), fields[1].strip()


def read_marks(path: Path) -> dict[str, float]:
    marks: dict[str, float] = {}
    for n, (submission, score) in enumerate(_rows(path), start=1):
        try:
            marks[submission] = float(score)
        except ValueError:
            raise ManifestError(f"{path.name} line {n}: the score is not a number") from None
    return marks


def recordings(root: Path, split: str, part: str) -> tuple[list[Recording], int]:
    """A split's recordings for one part with their submission's mark, and how many had no mark."""
    marks = read_marks(marks_file(root, split, part))
    found: list[Recording] = []
    unmarked = 0
    for ident, rel in _rows(root / LISTS / f"{split}-sla-{part}.tsv"):
        sub = submission_of(ident)
        if sub not in marks:
            unmarked += 1
            continue
        found.append(Recording(ident, root / rel, split, part, sub, marks[sub]))
    return found, unmarked


def ffmpeg_convert(flac: Path, wav: Path) -> None:
    """FLAC to 16 kHz mono 16-bit WAV, written next to its final name and then moved there, so a
    stopped run never leaves half a file that a later run would take as done."""
    if shutil.which("ffmpeg") is None:
        raise ManifestError("ffmpeg is not installed: it converts the corpus's FLAC to WAV")
    wav.parent.mkdir(parents=True, exist_ok=True)
    part = wav.with_suffix(".part.wav")
    subprocess.run(
        [
            *("ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(flac)),
            *("-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(part)),
        ],
        check=True,
    )
    part.replace(wav)


def check_licence(private: Path) -> None:
    note = private / "spk-001" / "LICENCE.txt"
    if not note.is_file() or not note.read_text(encoding="utf-8").strip():
        raise ManifestError(
            f"the corpus needs your licence note at {note}; nothing is read before it exists"
        )


def build(
    root: Path,
    out: Path,
    private: Path,
    splits: Iterable[str] = ("dev", "eval"),
    submissions: int = 0,
    convert: Convert | None = ffmpeg_convert,
    log: Callable[[str], None] = print,
) -> dict[str, int]:
    """Write the manifest and the overall marks under `out` (inside `private`), converting audio
    that has no WAV yet when `convert` is given. `submissions` > 0 keeps only the first N
    submissions of each split (all their parts), to time a small run before the whole corpus.
    Recordings whose FLAC is not there are counted and left out (the audio is a separate download).
    """
    check_licence(private)
    if not (root / MARKS).is_dir() or not (root / LISTS).is_dir():
        raise ManifestError(
            f"{root} is not the corpus folder: it has no {MARKS} or {LISTS}. "
            "If the archive extracted into a folder of the same name, give the inner one."
        )
    if not out.resolve().is_relative_to(private.resolve()):
        raise ManifestError(f"output must be under {private.resolve()} (git-ignored private data)")
    chosen = list(splits)
    if not chosen or any(s not in SPLITS for s in chosen):
        raise ManifestError(f"splits must be among {', '.join(SPLITS)}")
    out.mkdir(parents=True, exist_ok=True)
    counts = {"recordings": 0, "converted": 0, "no_audio": 0, "unmarked": 0, "submissions": 0}
    rows: list[dict[str, str]] = []
    overall_rows: list[dict[str, str]] = []
    for split in chosen:
        overall = read_marks(marks_file(root, split, "overall"))
        keep: set[str] | None = None
        if submissions > 0:
            keep = set(sorted(overall)[:submissions])
        for sub in sorted(overall):
            if keep is None or sub in keep:
                overall_rows.append({"test": sub, "split": split, "score": str(overall[sub])})
        counts["submissions"] += len(keep) if keep is not None else len(overall)
        for part in PARTS:
            found, unmarked = recordings(root, split, part)
            counts["unmarked"] += unmarked
            for r in found:
                if keep is not None and r.submission not in keep:
                    continue
                wav = out / "wav" / split / f"{r.id}.wav"
                if not wav.is_file():
                    if not r.flac.is_file():
                        counts["no_audio"] += 1
                        continue
                    if convert is None:
                        counts["no_audio"] += 1
                        continue
                    convert(r.flac, wav)
                    counts["converted"] += 1
                rows.append(
                    {
                        "id": r.id,
                        "audio": wav.relative_to(out).as_posix(),
                        "source": "corpus",
                        "speaker": "",
                        "split": split,
                        "test": r.submission,
                        "part": r.part,
                        "score": str(r.score),
                    }
                )
        log(f"{split}: {sum(1 for x in rows if x['split'] == split)} recordings so far")
    counts["recordings"] = len(rows)
    with (out / MANIFEST).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    with (out / OVERALL).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=("test", "split", "score"))
        w.writeheader()
        w.writerows(overall_rows)
    return counts
