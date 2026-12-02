"""Step 5.8: the criteria in a finished test's result, and the trend with the rater's bands."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from app.api import speaking as routes
from app.services.speaking_tests import CONSENT, SpeakingTests
from tests.pronunciation.test_recordings import speech_like

FOLDER = Path(__file__).resolve().parents[4] / "data" / "speaking" / "tests"
NOW = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)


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


def measured(
    pool: ConnectionPool,
    client: TestClient,
    owner: str,
    question: str,
    inside: int,
    hints: list[str],
) -> tuple[str, str]:
    """One finished strict sitting with one answer carrying the given pauses and hints."""
    sitting = client.post(
        "/speaking/tests",
        params={"learner_id": owner},
        json={"test_id": "t01", "consent": CONSENT},
    ).json()["id"]
    r = client.post(
        f"/speaking/tests/{sitting}/answers",
        params={"learner_id": owner, "question": question},
        content=speech_like(),
    )
    assert r.status_code == 200, r.text
    answer = r.json()["id"]
    measures = {
        "words": 50,
        "recording_seconds": 40.0,
        "speaking_seconds": 30.0,
        "short": False,
        "speech_rate": 100.0,
        "articulation_rate": 120.0,
        "pauses": {"count": inside, "inside_clause": inside, "between_clauses": 0, "long": 0},
        "fillers": {"count": 2},
        "longest_run": {"words": 9, "seconds": 3.0},
        "timeline": [[0.1, 20.0]],
        "pause_marks": [],
    }
    language = {
        "skipped": None,
        "guard": {},
        "repeats": [],
        "vocabulary": {
            "words": 50,
            "mtld": 40.0,
            "beyond_b1_share": 0.1,
            "unknown_share": 0.02,
            "repeated": [],
        },
        "hints": [{"kind": k, "text": "x", "suggestion": None} for k in hints],
    }
    with pool.connection() as conn:
        conn.execute(
            "update speaking_answers set transcript_status='done', transcript=%s, measures=%s, "
            "language=%s where id=%s",
            (Jsonb({"text": "x", "words": []}), Jsonb(measures), Jsonb(language), answer),
        )
    client.post(f"/speaking/tests/{sitting}/finish", params={"learner_id": owner})
    return sitting, answer


def test_a_finished_tests_result_carries_the_criteria_as_numbers(world: Any) -> None:
    client, owner, pool = world
    sitting, answer = measured(pool, client, owner, "p1-1-1", inside=6, hints=["grammar", "ending"])
    out = client.get(f"/speaking/tests/{sitting}", params={"learner_id": owner}).json()["criteria"]
    assert out["answers"] == 1 and out["checked_answers"] == 1
    assert out["fluency"]["pauses_inside_per_minute"] == 12.0  # 6 pauses in 30 s
    assert out["fluency"]["fillers_per_100_words"] == 4.0
    assert (
        out["grammar"]["hints_per_100_words"] == 2.0
        and out["grammar"]["endings_per_100_words"] == 2.0
    )
    assert out["vocabulary"]["mtld"] == 40.0 and out["pronunciation"] is None
    assert out["weakest"]["fluency"]["id"] == answer
    assert out["examples"]["fluency"][0]["question_id"] == "p1-1-1"
    assert not {"band", "score", "grade", "level"} & set(out)


def test_owner_replay_uses_playable_audio_and_disappears_when_it_expires(world: Any) -> None:
    client, owner, pool = world
    sitting, answer = measured(pool, client, owner, "p1-1-1", inside=0, hints=[])
    url = f"/speaking/tests/{sitting}"
    params = {"learner_id": owner}
    assert client.get(url, params=params).json()["pronunciation_replay"] == []
    with pool.connection() as conn:
        conn.execute(
            "update speaking_answers set quality='{\"problems\":[]}', transcript=%s where id=%s",
            (
                Jsonb(
                    {"words": [{"word": "example", "start": 0.2, "end": 0.6, "probability": 0.25}]}
                ),
                answer,
            ),
        )
        conn.execute("update speaking_tests set finished_at=null where id=%s", (sitting,))
    assert client.get(url, params=params).json()["pronunciation_replay"] is None
    assert client.post(f"{url}/finish", params=params).json()["pronunciation_replay"] == [
        {"answer_id": answer, "part": 1, "word": "example", "start": 0, "end": 1.1}
    ]
    with pool.connection() as conn:
        conn.execute("update speaking_answers set delete_after=%s where id=%s", (NOW, answer))
    assert client.get(url, params=params).json()["pronunciation_replay"] == []


def test_the_trend_lists_finished_sittings_newest_first_and_the_raters_own_bands(
    world: Any,
) -> None:
    client, owner, pool = world
    old, _ = measured(pool, client, owner, "p1-1-1", inside=8, hints=["grammar"] * 3)
    new, _ = measured(pool, client, owner, "p1-1-2", inside=3, hints=[])
    with pool.connection() as conn:
        conn.execute(
            "update speaking_tests set started_at=%s where id=%s", (NOW.replace(day=1), old)
        )
        conn.execute(
            "insert into progress_tests(learner_id,taken_on,skill,paper,timed,band,marked_by,"
            "snapshot,criteria) values "
            "(%s,'2026-12-02','speaking','Mock 1',true,6.0,'trained_rater','{}',%s)",
            (owner, Jsonb({"fc": 6, "lr": 6, "gra": 5, "p": 6})),
        )
        conn.execute(  # another skill's rating never appears here
            "insert into progress_tests(learner_id,taken_on,skill,paper,timed,band,marked_by,"
            "snapshot) values (%s,'2026-12-02','writing','Essay 1',true,6.5,'trained_rater','{}')",
            (owner,),
        )
    r = client.get("/speaking/trend", params={"learner_id": owner}).json()
    assert [s["id"] for s in r["sittings"]] == [new, old]
    assert r["sittings"][0]["fluency"]["pauses_inside_per_minute"] == 6.0
    assert r["sittings"][1]["grammar"]["hints_per_100_words"] == 6.0
    assert "examples" not in r["sittings"][0] and "weakest" not in r["sittings"][0]
    assert r["rated"] == [
        {
            "taken_on": "2026-12-02",
            "paper": "Mock 1",
            "marked_by": "trained_rater",
            "band": 6.0,
            "criteria": {"fc": 6, "lr": 6, "gra": 5, "p": 6},
        }
    ]


def test_the_trend_is_the_owners_and_skips_unfinished_or_unmeasured_sittings(world: Any) -> None:
    client, owner, _pool = world
    stranger = "00000000-0000-4000-8000-000000000bad"
    assert client.get("/speaking/trend", params={"learner_id": stranger}).status_code == 403
    open_one = client.post(
        "/speaking/tests",
        params={"learner_id": owner},
        json={"test_id": "t01", "consent": CONSENT},
    ).json()["id"]  # started, never finished
    assert open_one
    assert client.get("/speaking/trend", params={"learner_id": owner}).json()["sittings"] == []
