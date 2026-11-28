"""Step 5.10: a rater marks a kept Speaking test through the reviewer portal."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from app.api import review_portal as routes
from app.progress.cli import from_rater
from app.services import speaking_rating
from app.services.review_portal import ReviewPortal, create_batch, issue_token
from app.services.speaking_tests import SpeakingTests
from app.speaking.measures import Word, measure
from app.validation.sampling import everything
from app.validation.store import add_reviewer, effective_tier

NOW = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
FOLDER = Path(__file__).resolve().parents[4] / "data" / "speaking" / "tests"
TEXT = "I live in a small town near the sea and I like it very much."
BANDS = {"fc": 7, "lr": 6, "gra": 6, "p": 7}
MEASURES = measure([Word("hello", 0.1, 0.6)], [], set(), 3.0)


def sitting_of(conn: Any, learner: str, keep: bool = True, mode: str = "exam") -> tuple[str, str]:
    """A finished sitting with one answer (audio stored, a machine transcript)."""
    sit = conn.execute(
        "insert into speaking_tests(learner_id,test_id,test_sha256,consent,keep,mode,question_id,"
        "finished_at) values (%s,'t01','x','voice-v1',%s,%s,%s,%s) returning id::text",
        (learner, keep, mode, "p1-1-1" if mode == "guided" else None, NOW),
    ).fetchone()
    assert sit is not None
    ans = conn.execute(
        "insert into speaking_answers(sitting_id,question_id,part,question,audio,seconds,quality,"
        "transcript_status,transcript,measures) values (%s,'p1-1-1',1,'Where do you live?',"
        "'\\x52494646',20,'{}','done',%s,%s) returning id::text",
        (sit[0], Jsonb({"text": TEXT, "words": []}), Jsonb(MEASURES)),
    ).fetchone()
    assert ans is not None
    return str(sit[0]), str(ans[0])


def new_learner(conn: Any, name: str) -> str:
    row = conn.execute(
        "insert into learners(display_name) values (%s) returning id::text", (name,)
    ).fetchone()
    assert row is not None
    return str(row[0])


@pytest.fixture
def env(database_url: str) -> Iterator[dict[str, Any]]:
    pool = ConnectionPool(database_url, open=True)
    with pool.connection() as conn:
        for table in ("labels", "review_batches", "progress_tests", "speaking_answers"):
            conn.execute(f"delete from {table}")
        conn.execute("delete from speaking_tests")
        conn.execute("delete from reviewers")
        owner = new_learner(conn, "O")
        other = new_learner(conn, "X")
        kept, answer = sitting_of(conn, owner)
        unkept, _ = sitting_of(conn, owner, keep=False)
        sitting_of(conn, other)  # not an owner's
        guided, _ = sitting_of(conn, owner, mode="guided")
        rater = add_reviewer(conn, "Cô Lan", "ielts_rater", "10 năm", NOW)
        teacher = add_reviewer(conn, "Thầy Minh", "expert_teacher", "", NOW)
        tokens = {"rater": issue_token(conn, rater), "teacher": issue_token(conn, teacher)}
        batch = create_batch(conn, "Nói", "speaking_test", everything([kept], 1), 1)
    app = FastAPI()
    app.include_router(routes.create_router(ReviewPortal(lambda: pool, FOLDER, lambda: NOW)))
    yield {"client": TestClient(app), "pool": pool, "owner": owner, "other": other, "kept": kept,
           "unkept": unkept, "guided": guided, "answer": answer, "batch": batch,
           "tokens": tokens, "rater": rater}  # fmt: skip
    with pool.connection() as conn:
        for table in ("labels", "review_batches", "progress_tests", "speaking_answers"):
            conn.execute(f"delete from {table}")
        conn.execute("delete from speaking_tests")
        conn.execute("delete from reviewers")
    pool.close()


def h(token: str) -> dict[str, str]:
    return {"X-Reviewer-Token": token}


def test_only_the_owners_kept_finished_exam_tests_can_be_batched(env: dict[str, Any]) -> None:
    owners = {env["owner"]}
    with env["pool"].connection() as conn:
        assert speaking_rating.sittings(conn, env["owner"], owners) == [env["kept"]]
        assert speaking_rating.sittings(conn, env["owner"], owners, [env["unkept"]]) == []
        with pytest.raises(ValueError):
            speaking_rating.sittings(conn, env["other"], owners)  # not an owner
        conn.execute("update speaking_answers set audio=null where id::text=%s", (env["answer"],))
        assert speaking_rating.sittings(conn, env["owner"], owners) == []  # no recording left


def test_the_rater_sees_the_questions_and_recordings_and_no_numbers(env: dict[str, Any]) -> None:
    c, tok = env["client"], h(env["tokens"]["rater"])
    url = f"/review/batches/{env['batch']}"
    item = c.get(f"{url}/next", headers=tok).json()["item"]
    assert item == {
        "content_id": env["kept"],
        "content_type": "speaking_test",
        "answers": [
            {
                "id": env["answer"],
                "question_id": "p1-1-1",
                "part": 1,
                "question": "Where do you live?",
                "seconds": 20.0,
                "transcript": TEXT,
            }
        ],
    }
    assert "speech_rate" not in str(item) and "measures" not in str(item)
    audio = c.get(f"{url}/items/{env['kept']}/answers/{env['answer']}/audio", headers=tok)
    assert audio.status_code == 200 and audio.content == b"RIFF"
    assert audio.headers["cache-control"] == "no-store"
    teacher = h(env["tokens"]["teacher"])  # another role cannot reach the batch
    gone = c.get(f"{url}/items/{env['kept']}/answers/{env['answer']}/audio", headers=teacher)
    assert gone.status_code == 404


def test_audio_is_closed_to_other_sittings_and_to_other_batch_types(env: dict[str, Any]) -> None:
    c, tok = env["client"], h(env["tokens"]["rater"])
    url = f"/review/batches/{env['batch']}"
    for sitting in (env["unkept"], env["guided"]):  # not in the batch
        r = c.get(f"{url}/items/{sitting}/answers/{env['answer']}/audio", headers=tok)
        assert r.status_code == 404
    other_answer = "00000000-0000-4000-8000-000000000001"
    r = c.get(f"{url}/items/{env['kept']}/answers/{other_answer}/audio", headers=tok)
    assert r.status_code == 404
    with env["pool"].connection() as conn:  # no longer kept: nothing is served
        conn.execute("update speaking_tests set keep=false where id::text=%s", (env["kept"],))
    r = c.get(f"{url}/items/{env['kept']}/answers/{env['answer']}/audio", headers=tok)
    assert r.status_code == 404
    left = c.get(f"{url}/next", headers=tok).json()
    assert left["item"] is None and left["unavailable"] == 1


def post(env: dict[str, Any], body: dict[str, Any]) -> Any:
    return env["client"].post(
        f"/review/batches/{env['batch']}/items/{env['kept']}",
        headers=h(env["tokens"]["rater"]),
        json=body,
    )


def test_the_label_is_checked_and_gold(env: dict[str, Any]) -> None:
    segment = {"answer_id": env["answer"], "quote": "small town", "comment": "tốt"}
    good = {"bands": BANDS, "overall": 6.5, "note": "Nói tự nhiên.", "segments": [segment]}
    for bad in (
        {"bands": {"fc": 7, "lr": 6, "gra": 6}},  # a criterion missing
        {"bands": {**BANDS, "p": 10}},  # not 0-9
        {"bands": {**BANDS, "p": True}},  # a boolean is not a band
        {"bands": BANDS, "overall": 6.3},  # not a half step
        {"bands": BANDS, "overall": 9.5},
        {"verdict": "right"},  # a verdict is for other content
        {
            "bands": BANDS,
            "segments": [{"answer_id": env["answer"], "quote": "big city", "comment": "x"}],
        },
        {"bands": BANDS, "segments": [{"answer_id": env["unkept"], "quote": "x", "comment": "x"}]},
    ):
        assert post(env, bad).status_code == 422, bad
    assert post(env, {"bands": BANDS}).status_code == 200  # the overall band is optional
    assert post(env, good).status_code == 200  # a later label replaces the earlier one
    with env["pool"].connection() as conn:
        e = effective_tier(conn, "speaking_test", env["kept"], "criteria")
        assert (e.tier, e.value) == ("gold", "7/6/6/7")
        marks = speaking_rating.reviews(conn, env["kept"])
    assert len(marks) == 1 and marks[0]["rater"] == "Cô Lan"
    assert marks[0]["bands"] == BANDS and marks[0]["overall"] == 6.5
    assert marks[0]["comment"] == "Nói tự nhiên."
    assert marks[0]["segments"] == [
        {"answer_id": env["answer"], "quote": "small town", "comment": "tốt"}
    ]
    assert (
        env["client"]
        .get(f"/review/batches/{env['batch']}/next", headers=h(env["tokens"]["rater"]))
        .json()["done"]
        == 1
    )


def test_the_owner_sees_the_review_and_it_enters_the_progress_study_once(
    env: dict[str, Any],
) -> None:
    pool = env["pool"]
    assert post(env, {"bands": BANDS}).status_code == 200  # no overall band yet
    with pool.connection() as conn, pytest.raises(ValueError, match="overall"):
        from_rater(conn, env["owner"], env["kept"])
    assert post(env, {"bands": BANDS, "overall": 6.5}).status_code == 200
    app = FastAPI()
    from app.api import speaking as speaking_routes

    app.include_router(
        speaking_routes.create_router(
            SpeakingTests(lambda: pool, FOLDER, env["owner"], lambda: NOW)
        )
    )
    got = TestClient(app).get(f"/speaking/tests/{env['kept']}", params={"learner_id": env["owner"]})
    assert got.status_code == 200
    review = got.json()["rater_reviews"]
    assert [r["bands"] for r in review] == [BANDS] and review[0]["overall"] == 6.5
    with pool.connection() as conn:
        out = from_rater(conn, env["owner"], env["kept"])
        assert out["band"] == 6.5 and out["criteria"] == BANDS
        row = conn.execute(
            "select skill,timed,marked_by,band,criteria from progress_tests"
        ).fetchall()
        assert row == [("speaking", True, "trained_rater", 6.5, BANDS)]
        with pytest.raises(ValueError, match="already"):
            from_rater(conn, env["owner"], env["kept"])
        with pytest.raises(ValueError, match="not this learner"):
            from_rater(conn, env["other"], env["kept"])
