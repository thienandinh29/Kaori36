"""Reports that a hint, an AI point or a transcript is wrong (specs/speaking/step-5.9.md).

Learner feedback, Bronze: it says where to look and never decides a gate. Pure checks, small
database helpers, and a summary the owner runs: how often what was shown was reported, as a lower
bound (only what the owner chose to report), and the recogniser's word error rate from the
transcripts reported with what the learner really said.

    uv run python -m app.speaking.reports summary --learner ID \
        [--out ../../data/private/speaking-reports.json]
"""

import argparse
import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from app.evalkit.stats import clopper_pearson
from app.speaking import wer

TARGETS = ("hint", "ai_point", "transcript")
KINDS: dict[str, frozenset[str]] = {
    "hint": frozenset({"not_an_error", "misheard", "wrong_suggestion", "other"}),
    "ai_point": frozenset({"not_an_error", "misheard", "wrong_suggestion", "invented", "other"}),
    "transcript": frozenset({"misheard"}),
}
MAX_SAID = 4000
MAX_NOTE = 300
MAX_PER_ANSWER = 100
# what a reference may hold, per target: nothing else is stored
REF_KEYS: dict[str, frozenset[str]] = {
    "hint": frozenset({"text", "suggestion", "start_s", "end_s"}),
    "ai_point": frozenset({"quote"}),
    "transcript": frozenset(),
}


class BadReport(ValueError):
    """The report breaks a rule; the message says which."""


def clean_ref(target: str, ref: Mapping[str, Any]) -> dict[str, Any]:
    """The reference with only its allowed keys, short strings and plain numbers."""
    out: dict[str, Any] = {}
    for key in REF_KEYS[target]:
        value = ref.get(key)
        if value is None:
            continue
        if isinstance(value, str):
            out[key] = value.strip()[:400]
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            out[key] = round(float(value), 2)
        else:
            raise BadReport(f"{key} must be text or a number")
    if target == "hint" and not out.get("text"):
        raise BadReport("a hint report needs the hint's text")
    if target == "ai_point" and not out.get("quote"):
        raise BadReport("an AI point report needs its quote")
    return out


def ref_key(ref: Mapping[str, Any]) -> str:
    """A canonical hash: the same hint or point always gets the same key."""
    return hashlib.sha256(json.dumps(ref, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def check(
    target: str, kind: str, ref: Mapping[str, Any], said: str | None, note: str | None
) -> tuple[dict[str, Any], str | None, str | None]:
    """Validate a report; returns the cleaned reference, said and note."""
    if target not in TARGETS:
        raise BadReport("unknown target")
    if kind not in KINDS[target]:
        raise BadReport(f"{kind} does not fit a {target}")
    cleaned = clean_ref(target, ref)
    said = " ".join((said or "").split()) or None
    if said is not None and (target != "transcript" or len(said) > MAX_SAID):
        raise BadReport("what you said belongs only to a transcript report")
    note = " ".join((note or "").split()) or None
    if note is not None and len(note) > MAX_NOTE:
        raise BadReport("the note is too long")
    return cleaned, said, note


def save(
    conn: psycopg.Connection[Any],
    answer: UUID,
    learner: UUID,
    target: str,
    kind: str,
    ref: Mapping[str, Any],
    said: str | None,
    note: str | None,
) -> UUID:
    """Store a report; a second one on the same thing replaces the first."""
    cleaned, said, note = check(target, kind, ref, said, note)
    count = conn.execute("select count(*) from speaking_reports where answer_id=%s", (answer,))
    row = count.fetchone()
    key = ref_key(cleaned)
    exists = conn.execute(
        "select 1 from speaking_reports where answer_id=%s and target=%s and ref_key=%s",
        (answer, target, key),
    ).fetchone()
    if row is not None and row[0] >= MAX_PER_ANSWER and exists is None:
        raise BadReport("too many reports on one answer")
    saved = conn.execute(
        "insert into speaking_reports(answer_id,learner_id,target,kind,ref,ref_key,said,note) "
        "values (%s,%s,%s,%s,%s,%s,%s,%s) on conflict (answer_id,target,ref_key) do update set "
        "kind=excluded.kind, said=excluded.said, note=excluded.note, created_at=now() returning id",
        (answer, learner, target, kind, Jsonb(cleaned), key, said, note),
    ).fetchone()
    assert saved is not None
    return UUID(str(saved[0]))


def remove(conn: psycopg.Connection[Any], report: UUID, learner: UUID) -> bool:
    cur = conn.execute(
        "delete from speaking_reports where id=%s and learner_id=%s", (report, learner)
    )
    return cur.rowcount > 0


def for_answers(
    conn: psycopg.Connection[Any], answers: Sequence[UUID]
) -> dict[str, list[dict[str, Any]]]:
    """The reports on each answer, as the page shows them."""
    out: dict[str, list[dict[str, Any]]] = {}
    for r in conn.execute(
        "select answer_id,id,target,kind,ref,said,note from speaking_reports "
        "where answer_id = any(%s) order by created_at",
        (list(answers),),
    ).fetchall():
        out.setdefault(str(r[0]), []).append(
            {"id": str(r[1]), "target": r[2], "kind": r[3], "ref": r[4], "said": r[5], "note": r[6]}
        )
    return out


def _share(k: int, n: int) -> dict[str, Any]:
    low, high = clopper_pearson(k, n) if n else (None, None)
    return {
        "reported": k,
        "shown": n,
        "share": None if n == 0 else round(k / n, 3),
        "low": None if low is None else round(low, 3),
        "high": None if high is None else round(high, 3),
    }


def summary(conn: psycopg.Connection[Any], learner: UUID) -> dict[str, Any]:
    """How much of what was shown was reported, and the recogniser's word error rate."""
    rows = conn.execute(
        "select a.id,a.transcript,a.language,a.feedback_status,a.feedback "
        "from speaking_answers a join speaking_tests t on t.id=a.sitting_id "
        "where t.learner_id=%s and a.transcript_status='done'",
        (learner,),
    ).fetchall()
    hints = sum(len((r[2] or {}).get("hints") or []) for r in rows)
    points = sum(len((r[4] or {}).get("points") or []) for r in rows if r[3] == "done")
    reports = conn.execute(
        "select r.target,r.kind,r.said,a.transcript from speaking_reports r "
        "join speaking_answers a on a.id=r.answer_id where r.learner_id=%s",
        (learner,),
    ).fetchall()
    by_kind: dict[str, dict[str, int]] = {t: {} for t in TARGETS}
    for target, kind, _, _ in reports:
        by_kind[target][kind] = by_kind[target].get(kind, 0) + 1
    pairs = [
        wer.Pair(str(i), said, str((tr or {}).get("text", "")))
        for i, (target, _, said, tr) in enumerate(reports)
        if target == "transcript" and said
    ]
    return {
        "hints": {**_share(sum(by_kind["hint"].values()), hints), "by_kind": by_kind["hint"]},
        "ai_points": {
            **_share(sum(by_kind["ai_point"].values()), points),
            "by_kind": by_kind["ai_point"],
        },
        "transcripts": {
            "reported": sum(by_kind["transcript"].values()),
            "answers_checked": len(rows),
            "with_what_was_said": len(pairs),
        },
        "word_error_rate": wer.report(pairs) if pairs else None,
        "note": (
            "Only what the owner chose to report: a LOWER BOUND on how often a hint or an AI "
            "point is wrong, never the rate. Learner feedback (Bronze), not a label for a gate: "
            "a teacher decides. The word error rate is N-of-1 on the owner's voice."
        ),
    }


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - database
    from app.config import REPO_ROOT, get_settings

    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary")
    s.add_argument("--learner", required=True)
    s.add_argument(
        "--out", type=Path, default=REPO_ROOT / "data" / "private" / "speaking-reports.json"
    )
    args = p.parse_args(argv)
    with psycopg.connect(get_settings().database_url) as conn:
        out = summary(conn, UUID(args.learner))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "word_error_rate"}, indent=2))
    print(f"written to {args.out} (private: keep it out of git)")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
