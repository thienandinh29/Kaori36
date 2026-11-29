"""Step 5.6 T3: the corpus adapter on a made-up corpus with the real layout (no corpus data)."""

import csv
import shutil
from pathlib import Path

import pytest

from app.speaking.spk001 import corpus, manifest
from app.speaking.spk001.__main__ import main

# Two made-up submissions per split; P1 and P5 have several recordings, P3 and P4 one.
SUBS = {"dev": ["XX000A-00001", "XX000A-00002"], "eval": ["XX000A-00101", "XX000A-00102"]}
QUESTIONS = {"P1": ["P10005", "P10006"], "P3": ["P30017"], "P4": ["P40018"], "P5": ["P50019"]}


def make_corpus(tmp: Path, audio: bool = True) -> tuple[Path, Path]:
    private = tmp / "private"
    root = private / "spk-001" / "sandi-corpus-2025"
    (private / "spk-001").mkdir(parents=True)
    (private / "spk-001" / "LICENCE.txt").write_text("signed\n", encoding="utf-8")
    lists, marks = root / corpus.LISTS, root / corpus.MARKS
    lists.mkdir(parents=True)
    marks.mkdir(parents=True)
    for split, subs in SUBS.items():
        for part, qs in QUESTIONS.items():
            lines = []
            for s in subs:
                for q in qs:
                    rel = f"data/flac/{split}/01/{s}-{q}.flac"
                    lines.append(f"{s}-{q}\t{rel}")
                    if audio:
                        (root / rel).parent.mkdir(parents=True, exist_ok=True)
                        (root / rel).write_bytes(b"flac")
            (lists / f"{split}-sla-{part}.tsv").write_text("\n".join(lines) + "\n", "utf-8")
            scores = "".join(f"{s}\t{3.5 + i}\n" for i, s in enumerate(subs))
            (marks / f"{split}-sla-{part}.tsv").write_text(scores, "utf-8")
        overall = "".join(f"{s}\t{4.0 + i}\n" for i, s in enumerate(subs))
        (marks / f"{split}-sla-overall.tsv").write_text(overall, "utf-8")
        # the dev subset's files sit next to them and must not be taken for dev's
        (marks / f"{split}-subset-sla-P1.tsv").write_text("ZZ\t9\n", "utf-8")
    return root, private


def fake_convert(flac: Path, wav: Path) -> None:
    assert flac.read_bytes() == b"flac"
    wav.parent.mkdir(parents=True, exist_ok=True)
    wav.write_bytes(b"wav")


def test_submission_is_the_first_two_parts_of_a_recording_id() -> None:
    assert corpus.submission_of("SI114J-00011-P10005") == "SI114J-00011"
    with pytest.raises(manifest.ManifestError, match="three parts"):
        corpus.submission_of("SI114J-00011")


def test_the_manifest_gives_each_recording_its_submissions_part_mark(tmp_path: Path) -> None:
    root, private = make_corpus(tmp_path)
    out = private / "spk-001"
    logs: list[str] = []
    counts = corpus.build(root, out, private, convert=fake_convert, log=logs.append)
    # 2 submissions x (2 + 1 + 1 + 1) recordings x 2 splits
    assert counts == {
        "recordings": 20,
        "converted": 20,
        "no_audio": 0,
        "unmarked": 0,
        "submissions": 4,
    }
    items = manifest.load(out / corpus.MANIFEST)  # the existing rules accept it
    assert len(items) == 20 and {i.source for i in items} == {"corpus"}
    assert {i.speaker for i in items} == {""}  # the corpus has no speaker id
    first = next(i for i in items if i.id == "XX000A-00002-P10006")
    assert first.test == "XX000A-00002" and first.part == "P1" and first.split == "dev"
    assert first.score == 4.5  # the second submission's P1 mark
    with (out / corpus.OVERALL).open(encoding="utf-8") as f:
        overall = list(csv.DictReader(f))
    assert {r["test"]: float(r["score"]) for r in overall}["XX000A-00101"] == 4.0
    # nothing logged names a recording, a submission or a score
    assert not any("XX000A" in line for line in logs)


def test_a_rerun_converts_nothing_twice_and_a_small_run_keeps_whole_submissions(
    tmp_path: Path,
) -> None:
    root, private = make_corpus(tmp_path)
    out = private / "spk-001"
    small = corpus.build(root, out, private, submissions=1, convert=fake_convert, log=print)
    assert small["submissions"] == 2 and small["recordings"] == 10  # one per split, all parts
    again = corpus.build(root, out, private, convert=fake_convert, log=print)
    assert again["converted"] == 10 and again["recordings"] == 20  # only the rest is converted


def test_missing_audio_is_counted_and_left_out(tmp_path: Path) -> None:
    root, private = make_corpus(tmp_path, audio=False)
    out = private / "spk-001"
    counts = corpus.build(root, out, private, convert=fake_convert, log=print)
    assert counts["recordings"] == 0 and counts["no_audio"] == 20
    listed = corpus.build(root, out, private, convert=None, log=print)
    assert listed["no_audio"] == 20


def test_an_unmarked_recording_is_counted_and_a_bad_mark_stops_the_run(tmp_path: Path) -> None:
    root, private = make_corpus(tmp_path)
    marks = root / corpus.MARKS / "dev-sla-P3.tsv"
    marks.write_text("XX000A-00001\t3.5\n", "utf-8")  # the second submission has no P3 mark
    counts = corpus.build(root, private / "spk-001", private, convert=fake_convert, log=print)
    assert counts["unmarked"] == 1 and counts["recordings"] == 19
    marks.write_text("XX000A-00001\tnot-a-number\n", "utf-8")
    with pytest.raises(manifest.ManifestError, match="not a number"):
        corpus.build(root, private / "spk-001", private, convert=fake_convert, log=print)


def test_it_refuses_without_the_licence_note_outside_private_or_with_two_mark_files(
    tmp_path: Path,
) -> None:
    root, private = make_corpus(tmp_path)
    with pytest.raises(manifest.ManifestError, match="must be under"):
        corpus.build(root, tmp_path / "public", private, convert=fake_convert, log=print)
    with pytest.raises(manifest.ManifestError, match="splits"):
        corpus.build(root, private / "x", private, splits=["test"], convert=fake_convert)
    shutil.copy(root / corpus.MARKS / "dev-sla-P1.tsv", root / corpus.MARKS / "dev-old-P1.tsv")
    with pytest.raises(manifest.ManifestError, match="expected one mark file"):
        corpus.build(root, private / "x", private, convert=fake_convert, log=print)
    (private / "spk-001" / "LICENCE.txt").write_text("  \n", "utf-8")
    with pytest.raises(manifest.ManifestError, match="licence note"):
        corpus.build(root, private / "x", private, convert=fake_convert, log=print)


def test_the_command_refuses_without_the_licence_note(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # the command's own private folder is the repository's; a corpus outside it is still refused
    # before anything is read when the note is missing or output would leave data/private
    assert main(["corpus", str(tmp_path), "--out", str(tmp_path / "out")]) == 2
    assert "corpus:" in capsys.readouterr().err


def test_a_wrong_corpus_folder_is_named_as_such(tmp_path: Path) -> None:
    root, private = make_corpus(tmp_path)
    with pytest.raises(manifest.ManifestError, match="not the corpus folder"):
        corpus.build(root.parent, private / "out", private, convert=fake_convert, log=print)


def test_progress_reports_counts_time_and_time_left() -> None:
    from app.speaking.spk001.extract import progress

    line = progress({"done": 29, "failed": 1}, 30, 156, 600.0)
    assert line == "30/156 done (1 failed), 10.0 min, about 42 min left"
    assert progress({"done": 0, "failed": 0}, 0, 5, 0.0).endswith("about 0 min left")


def test_check_says_no_speaker_ids_for_corpus_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, private = make_corpus(tmp_path)
    out = private / "spk-001"
    corpus.build(root, out, private, convert=fake_convert, log=print)
    capsys.readouterr()
    assert main(["check", str(out / corpus.MANIFEST)]) == 0
    printed = capsys.readouterr().out
    assert "no speaker ids" in printed and "speakers 1" not in printed
