"""A rater marks a kept Speaking test (specs/speaking/step-5.10.md).

The pieces the reviewer portal uses for the `speaking_test` content type: which sittings may be
sent, what the rater sees (never a measure, a hint or an AI point), the label's checks, and what the
owner reads back. Nothing here makes a band: the numbers are the rater's own.
"""

from collections.abc import Mapping, Sequence
from typing import Any

import psycopg
from fastapi import HTTPException

CRITERIA = ("fc", "lr", "gra", "p")
MAX_SEGMENTS = 20
ASPECT = "criteria"


def sittings(
    conn: psycopg.Connection[Any], learner: str, owners: set[str], only: Sequence[str] = ()
) -> list[str]:
    """The owner's finished, kept examiner tests with a recording still stored (newest first)."""
    if learner not in owners:
        raise ValueError("only an owner's own recordings may be sent to a rater")
    rows = conn.execute(
        "select t.id::text from speaking_tests t where t.learner_id::text=%s and t.keep "
        "and t.mode='exam' and t.finished_at is not null and exists ("
        "select 1 from speaking_answers a where a.sitting_id=t.id and a.audio is not null) "
        "order by t.started_at desc",
        (learner,),
    ).fetchall()
    found = [r[0] for r in rows]
    return [s for s in found if s in only] if only else found


def view(conn: psycopg.Connection[Any], sitting: str) -> dict[str, Any] | None:
    """What the rater sees: the questions with their recordings and the machine transcript."""
    head = conn.execute(
        "select test_id from speaking_tests where id::text=%s and keep and mode='exam' "
        "and finished_at is not null",
        (sitting,),
    ).fetchone()
    if head is None:
        return None
    rows = conn.execute(
        "select id::text,question_id,part,question,seconds,transcript_status,transcript "
        "from speaking_answers where sitting_id::text=%s and audio is not null "
        "order by part, recorded_at",
        (sitting,),
    ).fetchall()
    if not rows:
        return None
    return {
        "content_id": sitting,
        "content_type": "speaking_test",
        "answers": [
            {
                "id": r[0],
                "question_id": r[1],
                "part": r[2],
                "question": r[3],
                "seconds": round(float(r[4]), 1),
                "transcript": r[6].get("text") if r[5] == "done" and r[6] else None,
            }
            for r in rows
        ],
    }


def audio(conn: psycopg.Connection[Any], sitting: str, answer: str) -> bytes:
    """One answer's recording, only while its sitting is kept and the audio is stored."""
    row = conn.execute(
        "select a.audio from speaking_answers a join speaking_tests t on t.id=a.sitting_id "
        "where a.id::text=%s and t.id::text=%s and t.keep and t.mode='exam' "
        "and a.audio is not null",
        (answer, sitting),
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không có bản ghi này.")
    return bytes(row[0])


def checked(
    conn: psycopg.Connection[Any],
    sitting: str,
    bands: Mapping[str, int] | None,
    overall: float | None,
    segments: Sequence[Any] | None,
) -> tuple[str, dict[str, Any]]:
    """The label's value and detail; a 422 for anything the rater should fix."""
    if bands is None or set(bands) != set(CRITERIA):
        raise HTTPException(422, "Hãy chấm đủ bốn tiêu chí.")
    if any(isinstance(v, bool) or not 0 <= v <= 9 for v in bands.values()):
        raise HTTPException(422, "Mỗi tiêu chí là một band nguyên từ 0 đến 9.")
    if overall is not None and not (0 <= overall <= 9 and overall * 2 == int(overall * 2)):
        raise HTTPException(422, "Band tổng là số từ 0 đến 9, bước 0,5.")
    given = list(segments or [])
    if len(given) > MAX_SEGMENTS:
        raise HTTPException(422, f"Tối đa {MAX_SEGMENTS} nhận xét đoạn.")
    texts = {
        r[0]: (r[2].get("text") or "") if r[1] == "done" and r[2] else ""
        for r in conn.execute(
            "select id::text,transcript_status,transcript from speaking_answers "
            "where sitting_id::text=%s",
            (sitting,),
        ).fetchall()
    }
    kept: list[dict[str, str]] = []
    for s in given:
        if s.answer_id not in texts or s.quote not in texts[s.answer_id]:
            raise HTTPException(422, "Đoạn trích không có trong lời chép của câu trả lời.")
        kept.append({"answer_id": s.answer_id, "quote": s.quote, "comment": s.comment})
    value = "/".join(str(bands[k]) for k in CRITERIA)
    detail = {"bands": {k: int(bands[k]) for k in CRITERIA}, "overall": overall, "segments": kept}
    return value, detail


def reviews(conn: psycopg.Connection[Any], sitting: str) -> list[dict[str, Any]]:
    """The raters' marks of a sitting for its owner, oldest first."""
    rows = conn.execute(
        "select r.display_name,l.detail,l.note,l.labelled_at from labels l "
        "join reviewers r on r.id=l.reviewer_id where l.content_type='speaking_test' "
        "and l.content_id=%s and l.aspect=%s and l.role='ielts_rater' order by l.labelled_at",
        (sitting, ASPECT),
    ).fetchall()
    return [
        {
            "rater": name,
            "bands": detail["bands"],
            "overall": detail.get("overall"),
            "comment": note,
            "segments": detail.get("segments", []),
            "at": at.isoformat(),
        }
        for name, detail, note, at in rows
    ]
