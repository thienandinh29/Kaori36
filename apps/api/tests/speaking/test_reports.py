"""Step 5.9: reporting that a hint, an AI point or a transcript is wrong."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from app.api import speaking as routes
from app.services.speaking_tests import CONSENT, SpeakingTests
from app.speaking import reports
from tests.pronunciation.test_recordings import speech_like

FOLDER = Path(__file__).resolve().parents[4] / "data" / "speaking" / "tests"
NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
HINT = {"text": "have", "suggestion": "has", "start_s": 1.0, "end_s": 1.4, "junk": "dropped"}


def test_a_report_must_fit_its_target_and_keeps_only_what_it_needs() -> None:
    ref, said, note = reports.check("hint", "not_an_error", HINT, None, " fine  really ")
    assert ref == {
        "text": "have",
        "suggestion": "has",
        "start_s": 1.0,
        "end_s": 1.4,
    }  # junk dropped
    assert said is None and note == "fine really"
    with pytest.raises(reports.BadReport, match="does not fit"):
        reports.check("transcript", "invented", {}, None, None)
    with pytest.raises(reports.BadReport, match="does not fit"):
        reports.check("hint", "invented", HINT, None, None)  # only an AI point can invent
    with pytest.raises(reports.BadReport, match="needs the hint"):
        reports.check("hint", "other", {}, None, None)
    with pytest.raises(reports.BadReport, match="quote"):
        reports.check("ai_point", "invented", {}, None, None)
    with pytest.raises(reports.BadReport, match="belongs only to a transcript"):
        reports.check("hint", "other", HINT, "what I said", None)
    ok, said, _ = reports.check("transcript", "misheard", {"anything": 1}, " I  said  it ", None)
    assert ok == {} and said == "I said it"
    with pytest.raises(reports.BadReport, match="too long"):
        reports.check("hint", "other", HINT, None, "x" * 301)
    with pytest.raises(reports.BadReport, match="unknown target"):
        reports.check("band", "other", {}, None, None)


def test_the_same_thing_always_has_the_same_key_whatever_the_order() -> None:
    assert reports.ref_key({"a": 1, "b": "x"}) == reports.ref_key({"b": "x", "a": 1})
    assert reports.ref_key({"quote": "a b c"}) != reports.ref_key({"quote": "a b d"})


@pytest.fixture
def world(database_url: str) -> Iterator[tuple[TestClient, str, ConnectionPool]]:
    pool = ConnectionPool(database_url, open=True)
    with pool.connection() as conn:
        row = conn.execute(
            "insert into learners(display_name) values ('Owner') returning id"
        ).fetchone()
        assert row is not None
        conn.execute("delete from speaking_answers")
    owner = str(row[0])
    app = FastAPI()
    app.include_router(
        routes.create_router(SpeakingTests(lambda: pool, FOLDER, owner, lambda: NOW))
    )
    yield TestClient(app), owner, pool
    pool.close()


def answered(client: TestClient, owner: str, pool: ConnectionPool, text: str) -> tuple[str, str]:
    sitting = client.post(
        "/speaking/tests",
        params={"learner_id": owner},
        json={"test_id": "t01", "consent": CONSENT},
    ).json()["id"]
    r = client.post(
        f"/speaking/tests/{sitting}/answers",
        params={"learner_id": owner, "question": "p1-1-1"},
        content=speech_like(),
    )
    answer = r.json()["id"]
    words = [
        {"word": w, "start": i * 0.5, "end": i * 0.5 + 0.4} for i, w in enumerate(text.split())
    ]
    language: dict[str, Any] = {
        "skipped": None,
        "guard": {},
        "repeats": [],
        "vocabulary": {
            "words": 5,
            "mtld": None,
            "beyond_b1_share": 0,
            "unknown_share": 0,
            "repeated": [],
        },
        "hints": [
            {"kind": "grammar", "text": "have", "suggestion": "has", "start_s": 1.0, "end_s": 1.4},
            {"kind": "ending", "text": "cat", "suggestion": "cats", "start_s": 2.0, "end_s": 2.4},
        ],
    }
    feedback = {"points": [{"kind": "issue", "quote": "two cat", "better": "two cats"}]}
    with pool.connection() as conn:
        conn.execute(
            "update speaking_answers set transcript_status='done', transcript=%s, measures=%s, "
            "language=%s, feedback_status='done', feedback=%s where id=%s",
            (
                Jsonb({"text": text, "words": words}),
                Jsonb(
                    {
                        "words": 5,
                        "speaking_seconds": 3.0,
                        "short": True,
                        "pauses": {
                            "count": 0,
                            "between_clauses": 0,
                            "inside_clause": 0,
                            "long": 0,
                        },
                        "fillers": {"count": 0},
                        "longest_run": {"words": 5},
                    }
                ),
                Jsonb(language),
                Jsonb(feedback),
                answer,
            ),
        )
    return sitting, answer


def post(client: TestClient, owner: str, answer: str, **body: Any) -> Any:
    return client.post(
        f"/speaking/answers/{answer}/reports", params={"learner_id": owner}, json=body
    )


def test_a_report_is_saved_shown_on_the_answer_replaced_and_taken_back(world: Any) -> None:
    client, owner, pool = world
    sitting, answer = answered(client, owner, pool, "my sister have two cat")
    made = post(client, owner, answer, target="hint", kind="not_an_error", ref=HINT)
    assert made.status_code == 201
    first = made.json()["id"]
    shown = client.get(f"/speaking/tests/{sitting}", params={"learner_id": owner}).json()
    reports_on = next(q["answer"]["reports"] for q in shown["questions"] if q["answer"])
    assert [(r["id"], r["target"], r["kind"]) for r in reports_on] == [
        (first, "hint", "not_an_error")
    ]
    assert reports_on[0]["ref"]["text"] == "have" and "junk" not in reports_on[0]["ref"]
    again = post(client, owner, answer, target="hint", kind="wrong_suggestion", ref=HINT).json()[
        "id"
    ]
    with pool.connection() as conn:  # the same hint: one report, the later kind
        rows = conn.execute("select kind from speaking_reports").fetchall()
    assert again == first and rows == [("wrong_suggestion",)]
    assert (
        client.delete(f"/speaking/reports/{first}", params={"learner_id": owner}).status_code == 204
    )
    assert (
        client.delete(f"/speaking/reports/{first}", params={"learner_id": owner}).status_code == 404
    )


def test_a_bad_report_a_stranger_and_someone_elses_answer_are_refused(world: Any) -> None:
    client, owner, pool = world
    _, answer = answered(client, owner, pool, "my sister have two cat")
    assert post(client, owner, answer, target="hint", kind="invented", ref=HINT).status_code == 422
    assert post(client, owner, answer, target="hint", kind="other", ref={}).status_code == 422
    other = "00000000-0000-4000-8000-000000000bad"
    assert post(client, other, answer, target="hint", kind="other", ref=HINT).status_code == 403
    assert (
        post(client, owner, "00000000-0000-4000-8000-000000000001", target="transcript",
             kind="misheard").status_code == 404
    )  # fmt: skip


def test_the_summary_counts_what_was_shown_and_reported_and_the_word_error_rate(world: Any) -> None:
    client, owner, pool = world
    _, answer = answered(client, owner, pool, "my sister have two cat")
    post(client, owner, answer, target="hint", kind="not_an_error", ref=HINT)
    post(client, owner, answer, target="ai_point", kind="invented", ref={"quote": "two cat"})
    post(client, owner, answer, target="transcript", kind="misheard", said="my sister has two cats")
    with pool.connection() as conn:
        out = reports.summary(conn, UUID(owner))
    assert out["hints"]["shown"] == 2 and out["hints"]["reported"] == 1
    assert out["hints"]["by_kind"] == {"not_an_error": 1}
    assert out["hints"]["share"] == 0.5 and out["hints"]["low"] < 0.5 < out["hints"]["high"]
    assert out["ai_points"]["shown"] == 1 and out["ai_points"]["by_kind"] == {"invented": 1}
    assert out["transcripts"] == {"reported": 1, "answers_checked": 1, "with_what_was_said": 1}
    # "have"->"has" and "cat"->"cats": 2 edits in 5 reference words
    wer = out["word_error_rate"]["fillers_kept"]
    assert wer["reference_words"] == 5 and wer["wer"] == 0.4
    assert "LOWER BOUND" in out["note"]
    assert not {"band", "score", "label", "gold"} & set(out)
