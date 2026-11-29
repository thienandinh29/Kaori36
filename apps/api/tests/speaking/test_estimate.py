"""Step 5.11: the trial band range (checks, comparison) and its flow on a real database."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

from app.api import speaking as routes
from app.progress.cli import results as rated_results
from app.services.speaking_tests import SpeakingTests
from app.speaking import estimate as est
from app.speaking.estimate_job import process_next_estimate
from app.speaking.measures import Word, measure
from app.validation.store import LabelIn, add_label, add_reviewer

FOLDER = Path(__file__).resolve().parents[4] / "data" / "speaking" / "tests"
NOW = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
TEXT = "I live in a small town near the sea and I really like the quiet life there"
ANSWERS = [
    {"question_id": "p1-1-1", "part": 1, "question": "Where do you live?", "text": TEXT,
     "speaking_seconds": 50},
    {"question_id": "p2-long", "part": 2, "question": "Describe a trip.", "text": TEXT,
     "speaking_seconds": 50},
    {"question_id": "p3-1", "part": 3, "question": "Why do people travel?", "text": TEXT,
     "speaking_seconds": 50},
]  # fmt: skip


def one(
    low: float = 6.0, high: float = 7.0, quote: str = "small town near the sea"
) -> dict[str, Any]:
    return {
        "low": low,
        "high": high,
        "reason_vi": "Bạn nói khá trôi chảy và đủ ý.",
        "quotes": [quote],
    }


def model_out(**over: Any) -> est.EstimateOut:
    body = {"fc": one(), "lr": one(5.5, 6.5), "gra": one(6.0, 6.5)} | over
    return est.EstimateOut.model_validate(body)


# --- pure --------------------------------------------------------------------------------------


def test_the_official_descriptors_are_the_three_criteria_bands_4_to_9() -> None:
    d = est.descriptors()
    assert d["sha256"] == "8f8f556a64da18eefdcd68bb6addcc261f0299d72e0461bcf9a2c1d2a5b9c56b"
    assert set(d["criteria"]) == {"fc", "lr", "gra"}  # no pronunciation: a model cannot hear
    for c in d["criteria"].values():
        assert sorted(c["bands"]) == [4, 5, 6, 7, 8, 9]
    assert "Hesitation may occasionally be used to find words or" in str(
        d["criteria"]["fc"]["bands"][8]
    )
    assert any("fully fit" in n for n in d["notes"]) and any("average" in n for n in d["notes"])


def test_the_prompt_carries_the_descriptors_the_counts_and_the_limits() -> None:
    s = est.system()
    assert "Band 7: Able to keep going and readily produce long turns" in s
    assert "never estimate or mention pronunciation" in s.lower().replace(
        "estimate or mention", "estimate or mention"
    )
    assert "never a single number" in s and "lower" in s
    u = est.prompt(ANSWERS, {
        "words": 300, "speaking_seconds": 150.0,
        "fluency": {"speech_rate": 120.0, "pauses_inside_per_minute": 4.0,
                    "pauses_between_per_minute": 3.0, "long_pauses": 1,
                    "fillers_per_100_words": 2.0, "repeats_per_100_words": None,
                    "longest_run_words": 12},
        "vocabulary": {"mtld": 40.0, "beyond_b1_share": 0.1, "unknown_share": 0.02},
        "grammar": {"hints_per_100_words": 1.0, "endings_per_100_words": 0.5},
    })  # fmt: skip
    assert "[Part 2] Question: Describe a trip." in u and TEXT in u
    assert "speech rate 120.0 words/min" in u and "repeated words or phrases not measured" in u


def test_a_range_is_half_bands_between_4_and_9_and_never_a_point_or_wide() -> None:
    kept = est.check(model_out(), ANSWERS)
    shown = kept.criteria["fc"]
    assert kept.dropped == {} and shown is not None and shown["low"] == 6.0
    for bad in (one(6.5, 6.5), one(5.0, 7.0), one(6.25, 7.0), one(3.0, 4.0), one(8.5, 9.5)):
        got = est.check(model_out(fc=bad), ANSWERS)
        assert got.criteria["fc"] is None and got.dropped["fc"] == "range", bad
        assert got.criteria["lr"] is not None  # the others stay


def test_a_criterion_needs_a_quote_that_is_in_a_transcript() -> None:
    for quote in ("a big city in the north", "small town", "I live"):  # absent, too short x2
        got = est.check(model_out(gra=one(quote=quote)), ANSWERS)
        assert got.criteria["gra"] is None and got.dropped["gra"] == "no_quote", quote
    mixed = one()
    mixed["quotes"] = ["not in the text at all", "quiet life there", "small town near the sea"]
    got = est.check(model_out(fc=mixed), ANSWERS)
    shown = got.criteria["fc"]
    assert shown is not None and [q["quote"] for q in shown["quotes"]] == [
        "quiet life there",
        "small town near the sea",
    ]
    assert shown["quotes"][0]["question_id"] == "p1-1-1"
    # curly quotes and spacing are folded, as for every other check
    spaced = one(quote="small  town\u00a0near the sea")
    assert est.check(model_out(fc=spaced), ANSWERS).criteria["fc"] is not None


def test_pronunciation_and_an_overall_band_never_get_through() -> None:
    body = {"fc": one(), "lr": one(), "gra": one(), "overall": 6.5, "p": one()}
    out = est.EstimateOut.model_validate(body)  # the extras are ignored, not kept
    assert not hasattr(out, "overall") and not hasattr(out, "p")
    for word in ("Phát âm của bạn tốt.", "Overall you are a 7.", "Giọng của bạn rõ ràng."):
        bad = one()
        bad["reason_vi"] = word + " Bạn nói đủ ý và rõ."
        got = est.check(model_out(lr=bad), ANSWERS)
        assert got.criteria["lr"] is None and got.dropped["lr"] == "reason", word


def test_a_test_needs_three_parts_and_two_minutes_of_speech() -> None:
    assert est.eligible(ANSWERS) is None
    assert est.eligible(ANSWERS[:2]) is not None  # Part 3 missing
    silent = [{**ANSWERS[0]}, {**ANSWERS[1]}, {**ANSWERS[2], "text": None}]
    assert est.eligible(silent) is not None  # Part 3 has no transcript
    short = [{**a, "speaking_seconds": 30} for a in ANSWERS]
    assert "dưới 2 phút" in str(est.eligible(short))


def rng(low: float, high: float) -> dict[str, Any]:
    return {"criteria": {"fc": {"low": low, "high": high}, "lr": {"low": low, "high": high},
                         "gra": {"low": low, "high": high}}}  # fmt: skip


def test_the_comparison_counts_inside_with_an_interval_and_signs_the_bias() -> None:
    pairs = [
        (rng(6.0, 7.0), {"fc": 6, "lr": 7, "gra": 5, "p": 6}),  # 2 inside, gra outside (below)
        (rng(6.0, 7.0), {"fc": 5, "lr": 6, "gra": 6, "p": 6}),
    ]
    c = est.comparison(pairs)
    assert c["tests"] == 2 and c["warning"] is False  # fewer than three rated tests
    fc = c["criteria"]["fc"]
    assert (fc["n"], fc["inside"], fc["share"]) == (2, 1, 0.5)
    assert fc["low"] is not None and fc["low"] < 0.5 < fc["high"]
    assert fc["bias"] == 1.0  # the AI midpoint 6.5 is above the rater's 6 and 5 on average
    assert c["criteria"]["gra"]["bias"] == 1.0


def test_the_warning_shows_after_three_rated_tests_when_two_of_them_were_missed() -> None:
    miss = (rng(6.0, 7.0), {"fc": 4, "lr": 4, "gra": 4, "p": 4})
    hit = (rng(6.0, 7.0), {"fc": 6, "lr": 6, "gra": 6, "p": 6})
    one_off = (rng(6.0, 7.0), {"fc": 4, "lr": 6, "gra": 6, "p": 4})  # only one criterion outside
    assert est.missed(*miss) and not est.missed(*hit) and not est.missed(*one_off)
    assert est.comparison([miss, hit, miss])["warning"] is True
    assert est.comparison([miss, hit, hit])["warning"] is False
    assert est.comparison([miss, miss])["warning"] is False  # not three yet
    assert (
        est.comparison([hit, hit, hit, miss, miss])["warning"] is False
    )  # only the first three count


def test_run_spread_is_the_largest_midpoint_gap_per_criterion() -> None:
    runs = [rng(6.0, 7.0), rng(5.0, 6.0), {"criteria": {"fc": None, "lr": {"low": 7.0, "high": 8.0},
                                                          "gra": None}}]  # fmt: skip
    s = est.spread(runs)
    assert s["runs"] == 3 and s["fc"] == 1.0 and s["lr"] == 2.0 and s["gra"] == 1.0
    assert est.spread(runs[:1])["fc"] is None  # one run has no spread


# --- a real database ---------------------------------------------------------------------------


class Scripted:
    """A model that returns what it is told and remembers what it was asked."""

    last_model = "scripted/model"

    def __init__(self, out: est.EstimateOut | Exception) -> None:
        self.out = out
        self.asked: list[tuple[str, str, str, type]] = []

    def complete[T: BaseModel](
        self, learner: Any, task: str, system: str, user: str, schema: type[T]
    ) -> T:
        self.asked.append((task, system, user, schema))
        if isinstance(self.out, Exception):
            raise self.out
        assert isinstance(self.out, schema)
        return self.out


def sitting_of(
    conn: Any, learner: str, seconds: float = 50.0, parts: tuple[int, ...] = (1, 2, 3)
) -> str:
    sit = conn.execute(
        "insert into speaking_tests(learner_id,test_id,test_sha256,consent,keep,mode,finished_at) "
        "values (%s,'t01','x','voice-v1',true,'exam',%s) returning id::text",
        (learner, NOW),
    ).fetchone()
    assert sit is not None
    for part, qid in zip((1, 2, 3), ("p1-1-1", "p2-long", "p3-1"), strict=True):
        if part not in parts:
            continue
        words = [Word(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate(TEXT.split() * 10)]
        m = measure(words[: int(seconds * 2)], [], set(), seconds + 2)
        lang: dict[str, Any] = {"skipped": None, "guard": {}, "repeats": [], "hints": [],
                "vocabulary": {"words": 100, "mtld": 40.0, "beyond_b1_share": 0.1,
                               "unknown_share": 0.02, "repeated": []}}  # fmt: skip
        conn.execute(
            "insert into speaking_answers(sitting_id,question_id,part,question,audio,seconds,"
            "quality,"
            "transcript_status,transcript,measures,language) values "
            "(%s,%s,%s,'Q?','\\x52494646',%s,'{}','done',%s,%s,%s)",
            (
                sit[0],
                qid,
                part,
                seconds + 2,
                Jsonb({"text": TEXT, "words": []}),
                Jsonb(m),
                Jsonb(lang),
            ),
        )
    return str(sit[0])


@pytest.fixture
def world(database_url: str) -> Iterator[dict[str, Any]]:
    pool = ConnectionPool(database_url, open=True)
    with pool.connection() as conn:
        for table in ("speaking_estimates", "labels", "reviewers", "speaking_answers"):
            conn.execute(f"delete from {table}")
        conn.execute("delete from speaking_tests")
        row = conn.execute(
            "insert into learners(display_name) values ('O') returning id::text"
        ).fetchone()
        other = conn.execute(
            "insert into learners(display_name) values ('X') returning id::text"
        ).fetchone()
        assert row is not None and other is not None
    owner, stranger = row[0], other[0]
    app = FastAPI()
    app.include_router(
        routes.create_router(SpeakingTests(lambda: pool, FOLDER, owner, lambda: NOW))
    )
    yield {
        "client": TestClient(app),
        "pool": pool,
        "owner": owner,
        "other": stranger,
        "url": database_url,
    }
    with pool.connection() as conn:
        for table in ("speaking_estimates", "labels", "reviewers", "speaking_answers"):
            conn.execute(f"delete from {table}")
        conn.execute("delete from speaking_tests")
    pool.close()


def ask(w: dict[str, Any], sitting: str, consent: str = est.CONSENT, who: str | None = None) -> Any:
    return w["client"].post(
        f"/speaking/tests/{sitting}/estimate",
        params={"learner_id": who or w["owner"]},
        json={"consent": consent},
    )


def state(w: dict[str, Any], sitting: str) -> dict[str, Any]:
    r = w["client"].get(f"/speaking/tests/{sitting}/estimate", params={"learner_id": w["owner"]})
    assert r.status_code == 200, r.text
    out: dict[str, Any] = r.json()
    return out


def test_a_run_needs_the_notice_a_finished_full_test_and_the_owner(world: dict[str, Any]) -> None:
    w = world
    with w["pool"].connection() as conn:
        full = sitting_of(conn, w["owner"])
        short = sitting_of(conn, w["owner"], seconds=20.0)
        no_part_3 = sitting_of(conn, w["owner"], parts=(1, 2))
        stranger = sitting_of(conn, w["other"])
    assert ask(w, full, consent="x").status_code == 422  # no notice
    assert ask(w, short).status_code == 409 and "dưới 2 phút" in ask(w, short).json()["detail"]
    assert ask(w, no_part_3).status_code == 409
    assert ask(w, stranger).status_code in (403, 404)  # not the owner's test, not an owner
    assert state(w, full)["can_ask"] is True and state(w, short)["can_ask"] is False
    assert ask(w, full).json() == {"status": "queued"}
    assert ask(w, full).json() == {"status": "queued"}  # a second press does not queue a second run
    with w["pool"].connection() as conn:
        assert conn.execute("select count(*) from speaking_estimates").fetchone() == (1,)


def test_a_run_sends_the_model_the_descriptors_and_stores_checked_ranges(
    world: dict[str, Any],
) -> None:
    w = world
    with w["pool"].connection() as conn:
        sitting = sitting_of(conn, w["owner"])
    ask(w, sitting)
    model = Scripted(model_out(gra=one(quote="a quote that is not there")))
    assert process_next_estimate(w["url"], model) is True
    assert process_next_estimate(w["url"], model) is False  # nothing else is queued
    task, system, user, _ = model.asked[0]
    assert task == "speaking_estimate" and "OFFICIAL BAND DESCRIPTORS" in system
    assert (
        TEXT in user
        and "speech rate" in user
        and "audio" not in user.lower().replace("from the audio", "")
    )
    s = state(w, sitting)
    assert s["status"] == "done" and s["latest"]["run_no"] == 1
    crit = s["latest"]["criteria"]
    assert crit["fc"]["low"] == 6.0 and crit["fc"]["quotes"][0]["question_id"] == "p1-1-1"
    assert crit["gra"] is None  # its only quote was not in the transcript
    assert set(crit) == {"fc", "lr", "gra"}  # never an overall band, never pronunciation
    assert s["rater"] is None and s["comparison"] is None
    full = w["client"].get(f"/speaking/tests/{sitting}", params={"learner_id": w["owner"]}).json()
    assert full["estimate"]["latest"]["criteria"]["fc"]["high"] == 7.0
    with w["pool"].connection() as conn:  # nothing reaches the progress study
        assert rated_results(conn, w["owner"]) == []


def test_three_runs_at_most_and_each_earlier_range_stays_visible(world: dict[str, Any]) -> None:
    w = world
    with w["pool"].connection() as conn:
        sitting = sitting_of(conn, w["owner"])
    for i, (low, high) in enumerate([(6.0, 7.0), (5.0, 6.0), (6.5, 7.0)], start=1):
        assert ask(w, sitting).status_code == 202
        process_next_estimate(w["url"], Scripted(model_out(fc=one(low, high))))
        assert state(w, sitting)["latest"]["run_no"] == i
    s = state(w, sitting)
    assert s["runs_left"] == 0 and s["can_ask"] is False
    assert [e["ranges"]["fc"] for e in s["earlier"]] == [[6.0, 7.0], [5.0, 6.0]]
    assert ask(w, sitting).status_code == 409


def test_a_failed_run_says_why_and_still_counts(world: dict[str, Any]) -> None:
    w = world
    with w["pool"].connection() as conn:
        sitting = sitting_of(conn, w["owner"])
    ask(w, sitting)
    process_next_estimate(w["url"], Scripted(RuntimeError("boom")))
    s = state(w, sitting)
    assert s["status"] == "failed" and "thử lại" in s["failed"] and s["latest"] is None
    assert s["can_ask"] is True and s["runs_left"] == 2
    ask(w, sitting)
    process_next_estimate(w["url"], None)  # no model configured here
    assert "chưa được bật" in state(w, sitting)["failed"]
    ask(w, sitting)
    refused = Scripted(model_out(fc=one(6.5, 6.5), lr=one(6.5, 6.5), gra=one(6.5, 6.5)))
    process_next_estimate(w["url"], refused)  # three points: nothing may be shown
    assert state(w, sitting)["failed"] and state(w, sitting)["can_ask"] is False


def test_the_raters_bands_and_the_comparison_sit_beside_the_ranges(world: dict[str, Any]) -> None:
    w = world
    with w["pool"].connection() as conn:
        rater = add_reviewer(conn, "Cô Lan", "ielts_rater", "x", NOW)
        sittings = [sitting_of(conn, w["owner"]) for _ in range(3)]
    for i, sitting in enumerate(sittings):
        ask(w, sitting)
        process_next_estimate(
            w["url"], Scripted(model_out(fc=one(6.0, 7.0), lr=one(6.0, 7.0), gra=one(6.0, 7.0)))
        )
        bands = (
            {"fc": 4, "lr": 4, "gra": 4, "p": 6} if i < 2 else {"fc": 6, "lr": 6, "gra": 6, "p": 6}
        )
        with w["pool"].connection() as conn:
            add_label(conn, LabelIn(
                content_type="speaking_test", content_id=sitting, aspect="criteria",
                value="/".join(str(bands[k]) for k in ("fc", "lr", "gra", "p")), role="ielts_rater",
                reviewer_id=rater, detail={"bands": bands, "overall": None, "segments": []},
                labelled_at=NOW))  # fmt: skip
    s = state(w, sittings[2])
    assert s["rater"]["bands"] == {"fc": 6, "lr": 6, "gra": 6, "p": 6}
    c = s["comparison"]
    assert c["tests"] == 3 and c["missed_of_first"] == 2 and c["warning"] is True
    assert c["criteria"]["fc"]["inside"] == 1 and c["criteria"]["fc"]["n"] == 3
    assert c["criteria"]["fc"]["bias"] == pytest.approx(2.5 * 2 / 3 + 0.5 / 3 - 0.0, abs=1.0)
    pairs, spreads, estimated = est.collect(w["pool"].connection().__enter__(), w["owner"])
    assert len(pairs) == 3 and estimated == 3 and len(spreads) == 3
