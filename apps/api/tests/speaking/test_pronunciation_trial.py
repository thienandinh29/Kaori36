"""Step 5.14: a confirmed original recording contributes only its aligned sounds."""

import io
import wave
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from app.api.speaking import create_router
from app.services.speaking_tests import CONSENT, SpeakingTests
from app.speaking.pronunciation_trial import CONSENT as TRIAL_CONSENT
from app.speaking.pronunciation_trial import analyse, process_next, summary
from tests.pronunciation.test_recordings import speech_like

FOLDER = Path(__file__).resolve().parents[4] / "data" / "speaking" / "tests"


def timed() -> dict[str, list[dict[str, str | float]]]:
    return {
        "words": [
            {"word": "Hello,", "start": 0.1, "end": 0.4, "probability": 0.8},
            {"word": "42", "start": 0.4, "end": 0.6, "probability": 0.8},
            {"word": "world", "start": 0.6, "end": 0.9, "probability": 0.9},
        ]
    }


def test_unusable_words_break_the_alignment_groups() -> None:
    calls = []

    def score(audio: bytes, phones: list[str]) -> dict[str, object]:
        with wave.open(io.BytesIO(audio)) as source:
            calls.append((source.getnframes(), phones))
        return {"phones": [{"phone": p, "gop": 0.0} for p in phones]}

    result = analyse(
        speech_like(), timed(), lambda _: {"hello": "h", "world": "w"}, score, {"h", "w"}
    )
    assert calls == [(4800, ["h"]), (4800, ["w"])]
    assert result == {"sum": 200, "words": 2, "phones": 2}


def test_average_is_weighted_by_aligned_phones() -> None:
    rows = [
        ("a", "done", False, 6, {"words": 6, "phones": 5, "sum": 500}),
        ("b", "done", True, 20, {"words": 10, "phones": 15, "sum": 750}),
        ("c", None, False, 10, None),
    ]
    result = summary(rows, True)
    assert result["average"] == 62.5
    assert (result["scored"], result["recorded"], result["words"], result["transcribed_words"]) == (
        2,
        3,
        16,
        36,
    )


def test_a_service_timeout_keeps_only_the_already_aligned_words() -> None:
    def score(_: bytes, phones: list[str]) -> dict[str, object]:
        if phones == ["w"]:
            raise TimeoutError
        return {"phones": [{"phone": p, "gop": 0.0} for p in phones]}

    result = analyse(
        speech_like(), timed(), lambda _: {"hello": "h", "world": "w"}, score, {"h", "w"}
    )
    assert result == {"sum": 100, "words": 1, "phones": 1}


def test_finished_owner_mock_queues_confirmed_answers_and_skips_expired(database_url: str) -> None:
    with ConnectionPool(database_url) as pool:
        with pool.connection() as conn:
            row = conn.execute(
                "insert into learners(display_name) values ('Sound trial owner') returning id"
            ).fetchone()
            assert row is not None
            owner = str(row[0])
        app = FastAPI()
        app.include_router(
            create_router(
                SpeakingTests(
                    lambda: pool,
                    FOLDER,
                    owner,
                    transcripts=True,
                    pronunciation_trial_available=True,
                )
            )
        )
        client = TestClient(app)
        q = {"learner_id": owner}
        sitting = client.post(
            "/speaking/tests", params=q, json={"test_id": "t01", "consent": CONSENT}
        ).json()["id"]
        path = f"/speaking/tests/{sitting}/pronunciation-trial"
        ids = [
            client.post(
                f"/speaking/tests/{sitting}/answers",
                params={**q, "question": question},
                content=speech_like(),
            ).json()["id"]
            for question in ("p1-1-1", "p1-1-2", "p1-1-3")
        ]
        request = {"consent": TRIAL_CONSENT, "answer_ids": ids[:2]}
        assert client.post(path, params=q, json=request).status_code == 404
        with pool.connection() as conn:
            conn.execute(
                "update speaking_answers set transcript_status='done', transcript=%s "
                "where id=any(%s::uuid[])",
                (Jsonb(timed()), ids),
            )
        assert client.post(f"/speaking/tests/{sitting}/finish", params=q).status_code == 200
        assert (
            client.get(
                path, params={"learner_id": "00000000-0000-4000-8000-000000000bad"}
            ).status_code
            == 403
        )
        assert client.post(path, params=q, json={**request, "consent": "old"}).status_code == 422
        assert client.post(path, params=q, json=request).status_code == 202
        assert client.post(path, params=q, json=request).status_code == 202
        with pool.connection() as conn:
            conn.execute("update speaking_answers set delete_after=now() where id=%s", (ids[1],))

        def score(_: bytes, phones: list[str]) -> dict[str, object]:
            return {"phones": [{"phone": p, "gop": 0.0} for p in phones]}

        def phonemize(_: object) -> dict[str, str]:
            return {"hello": "h", "world": "w"}

        assert process_next(database_url, phonemize, score, {"h", "w"})
        assert process_next(database_url, phonemize, score, {"h", "w"})
        assert not process_next(database_url, phonemize, score, {"h", "w"})
        state = client.get(path, params=q).json()
        assert (state["average"], state["scored"], state["recorded"], state["words"]) == (
            100,
            1,
            3,
            2,
        )
        assert {r["id"]: r["status"] for r in state["answers"]} == {
            ids[0]: "done",
            ids[1]: "unscored",
            ids[2]: None,
        }
