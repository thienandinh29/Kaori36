"""Step 4.3f (CP4b on the bank): explanations, traps and tags, with their two kinds of check."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg
import pytest

from app.reading import explain as ex
from app.reading.explain import CheckReply, ClaimMark, ExplainOut, TrapPick
from app.reading.items import Completion, Headings, Mcq, Tfng, presented
from app.reading.own_test import MCQ_TRAPS as OWN_MCQ_TRAPS
from app.reading.pipeline import sha256, store
from tests.reading.test_generation import PASSAGE, generated

NOW = datetime(2026, 11, 29, 9, 0, tzinfo=UTC)
WHY = "Bài nói rõ điều này nên đáp án đúng, bạn hãy đọc câu được trích."
KEY_QUOTE = "They eat the honey they stored in summer."


def items() -> dict[str, Any]:
    from app.reading.generate import build

    kept, dropped = build("bees", PASSAGE, generated())
    assert not dropped
    return {i.id: i for i in kept}


def good_mcq(**over: Any) -> ExplainOut:
    body: dict[str, Any] = {
        "key": {"why_vi": WHY, "quotes": [KEY_QUOTE]},
        "wrong": [
            {"option": "Nectar from flowers", "trap": "word_match", "why_vi": WHY,
             "quotes": ["Worker bees collect nectar from flowers."]},
            {"option": "Pollen", "trap": "not_stated", "why_vi": WHY, "quotes": []},
            {"option": "Leaves", "trap": "outside_knowledge", "why_vi": WHY, "quotes": []},
        ],
        "tags": ["scan_detail", "paraphrase"],
    }  # fmt: skip
    body.update(over)
    return ExplainOut.model_validate(body)


def test_the_closed_lists_match_what_4_3d_uses_and_the_spec() -> None:
    assert ex.MCQ_TRAPS == OWN_MCQ_TRAPS
    assert set(ex.TAGS) == {
        "scan_detail", "paraphrase", "inference", "vocab_context", "fng_logic", "main_idea",
    }  # fmt: skip
    assert set(ex.TRAP_VI) == set(ex.MCQ_TRAPS) | set(ex.HEADING_TRAPS)


def test_a_good_multiple_choice_explanation_is_kept_in_the_stored_order() -> None:
    item = items()["bees-mcq-1"]
    assert isinstance(item, Mcq) and item.key == 1
    got = ex.check(good_mcq(), item, PASSAGE)
    assert got.problems == [] and got.tags == ["scan_detail", "paraphrase"]
    assert got.explanation is not None
    assert [w["index"] for w in got.explanation["wrong"]] == [0, 2, 3]  # not the key (1)
    assert got.explanation["wrong"][0]["option"] == "Nectar from flowers"
    assert got.explanation["key"]["quotes"] == [KEY_QUOTE]


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({"tags": []}, "tags must be"),
        ({"tags": ["scan_detail", "scan_detail"]}, "tags must be"),
        ({"tags": ["a", "b", "c", "d"]}, "tags must be"),
        ({"tags": ["telepathy"]}, "not on the list"),
        ({"tags": ["fng_logic"]}, "True/False/Not Given only"),
        ({"key": {"why_vi": WHY, "quotes": []}}, "no quote"),
        ({"key": {"why_vi": WHY, "quotes": ["Bees live on the moon."]}}, "not in the passage"),
        ({"key": {"why_vi": WHY, "quotes": ["Bees live in large colonies."]}}, "overlaps"),
        ({"key": {"why_vi": "Ngắn quá", "quotes": [KEY_QUOTE]}}, "characters"),
        ({"key": {"why_vi": "This is English only, with no Vietnamese at all in it.",
                  "quotes": [KEY_QUOTE]}}, "not in Vietnamese"),
        ({"key": {"why_vi": WHY + " Đây là band 7.", "quotes": [KEY_QUOTE]}}, "band"),
        ({"key": {"why_vi": WHY + "x" * 400, "quotes": [KEY_QUOTE]}}, "characters"),
    ],
)  # fmt: skip
def test_each_code_check_drops_an_explanation(change: dict[str, Any], fragment: str) -> None:
    got = ex.check(good_mcq(**change), items()["bees-mcq-1"], PASSAGE)
    assert got.explanation is None and any(fragment in p for p in got.problems), got.problems


def test_wrong_parts_must_cover_every_wrong_option_by_its_exact_text() -> None:
    item = items()["bees-mcq-1"]
    wrong = good_mcq().wrong
    missing = ex.check(good_mcq(wrong=[w.model_dump() for w in wrong[:2]]), item, PASSAGE)
    assert any("not explained" in p and "Leaves" in p for p in missing.problems)
    key_as_wrong = good_mcq(
        wrong=[w.model_dump() for w in wrong]
        + [{"option": "Stored honey", "trap": "opposite", "why_vi": WHY, "quotes": [KEY_QUOTE]}]
    )
    assert any("key" in p for p in ex.check(key_as_wrong, item, PASSAGE).problems)
    twice = good_mcq(wrong=[w.model_dump() for w in wrong] + [wrong[0].model_dump()])
    assert any("twice" in p for p in ex.check(twice, item, PASSAGE).problems)
    bad_trap = good_mcq(
        wrong=[{**wrong[0].model_dump(), "trap": "detail_not_main"}]
        + [w.model_dump() for w in wrong[1:]]
    )
    assert any("not allowed here" in p for p in ex.check(bad_trap, item, PASSAGE).problems)
    # a trap that rests on what the passage says needs a quote; the three that do not, need none
    no_quote = good_mcq(
        wrong=[{**wrong[0].model_dump(), "quotes": []}] + [w.model_dump() for w in wrong[1:]]
    )
    assert any("needs a quote" in p for p in ex.check(no_quote, item, PASSAGE).problems)
    shouted = good_mcq(
        wrong=[{**wrong[0].model_dump(), "option": "  Nectar   from FLOWERS "}]
        + [w.model_dump() for w in wrong[1:]]
    )
    assert ex.check(shouted, item, PASSAGE).problems  # exact text, case included


def test_true_false_not_given_and_completion_have_only_the_keys_part() -> None:
    tfng = items()["bees-tfng-1"]
    assert isinstance(tfng, Tfng)
    out = ExplainOut.model_validate(
        {
            "key": {
                "why_vi": WHY,
                "quotes": ["A single colony can hold up to sixty thousand bees."],
            },
            "wrong": [{"option": "x", "trap": "opposite", "why_vi": WHY, "quotes": []}],
            "tags": ["scan_detail", "fng_logic"],
        }
    )
    got = ex.check(out, tfng, PASSAGE)
    assert got.explanation is not None and got.explanation["wrong"] == []  # ignored, not an error
    ng = items()["bees-tfng-2"]
    assert isinstance(ng, Tfng) and ng.evidence == ()
    near = ExplainOut.model_validate(
        {
            "key": {"why_vi": WHY, "quotes": ["Worker bees collect nectar from flowers."]},
            "tags": ["fng_logic"],
        }
    )
    assert ex.check(near, ng, PASSAGE).explanation is not None  # no evidence: the closest sentence
    comp = items()["bees-completion-1"]
    assert isinstance(comp, Completion)
    out2 = ExplainOut.model_validate(
        {
            "key": {"why_vi": WHY, "quotes": ["They turn the nectar into honey inside the hive."]},
            "tags": ["vocab_context"],
        }
    )
    assert ex.check(out2, comp, PASSAGE).explanation is not None


def test_headings_explain_the_unused_headings_only() -> None:
    item = items()["bees-headings-1"]
    assert isinstance(item, Headings)
    out = ExplainOut.model_validate(
        {
            "key": {"why_vi": WHY, "quotes": ["Honey bees live in large colonies."]},
            "wrong": [
                {"option": "Bee dances", "trap": "detail_not_main", "why_vi": WHY,
                 "quotes": ["Worker bees collect nectar from flowers."]},
                {"option": "Enemies of bees", "trap": "wrong_part", "why_vi": WHY,
                 "quotes": ["In winter the bees stay together to keep warm."]},
            ],
            "tags": ["main_idea"],
        }
    )  # fmt: skip
    got = ex.check(out, item, PASSAGE)
    assert got.explanation is not None and [w["index"] for w in got.explanation["wrong"]] == [3, 4]
    used = out.model_copy(
        update={"wrong": [*out.wrong, out.wrong[0].model_copy(update={"option": "Making honey"})]}
    )
    assert any("not a wrong option" in p for p in ex.check(used, item, PASSAGE).problems)
    mcq_trap = out.model_copy(
        update={"wrong": [out.wrong[0].model_copy(update={"trap": "opposite"}), out.wrong[1]]}
    )
    assert any("not allowed here" in p for p in ex.check(mcq_trap, item, PASSAGE).problems)


def test_the_prompt_shows_the_key_and_the_checker_never_sees_one() -> None:
    item = items()["bees-mcq-1"]
    p = ex.prompt(item, PASSAGE)
    assert "B. Stored honey (KEY)" in p and "Trap names allowed: word_match" in p
    assert "Tag names allowed" in p and "fng_logic" in p
    explanation = ex.check(good_mcq(), item, PASSAGE).explanation
    assert explanation is not None
    numbered = ex.claims(explanation)
    assert len(numbered) == 4 and numbered[0].startswith(WHY)  # the key's claim is first
    assert "kiểu bẫy" not in numbered[1]  # the checker is never told the trap name
    cp = ex.check_prompt(item, PASSAGE, numbered)
    assert "(KEY)" not in cp and "[1] " in cp and "[4] " in cp and "Skill names" in cp
    assert "Trap names" in cp and "word_match" in cp
    shown = ex.question_text(item)
    assert shown.splitlines()[0].startswith("What do the bees eat")
    shown_options = [f"{'ABCD'[i]}. {o}" for i, o in enumerate(presented(item).options)]
    assert shown.splitlines()[1:] == shown_options  # the order learners see, not the stored one


GOOD_PICKS = {2: "word_match", 3: "not_stated", 4: "outside_knowledge"}  # good_mcq()'s traps


def reply(marks: list[bool], tags: list[str], picks: dict[int, str] | None = None) -> CheckReply:
    """A checker reply: a mark per claim and, by default, a trap pick equal to the generator's."""
    chosen = GOOD_PICKS if picks is None else picks
    return CheckReply(
        claims=[ClaimMark(n=i, supported=m) for i, m in enumerate(marks, 1)],
        tags=tags,
        traps=[TrapPick(n=n, trap=t) for n, t in chosen.items() if n <= len(marks)],
    )


def test_a_check_keeps_supported_parts_and_agreed_tags_and_drops_the_rest() -> None:
    item = items()["bees-mcq-1"]
    got = ex.check(good_mcq(), item, PASSAGE)
    assert got.explanation is not None
    proposed = ["scan_detail", "paraphrase"]
    all_ok = ex.decide(got.explanation, proposed, reply([True] * 4, ["scan_detail", "inference"]))
    assert all_ok is not None and all_ok.status == "verified"
    assert all_ok.tags == ["scan_detail"]  # only where both chose it
    assert all_ok.explanation is not None and len(all_ok.explanation["wrong"]) == 3
    one_wrong = ex.decide(
        got.explanation, proposed, reply([True, True, False, True], ["paraphrase"])
    )
    assert one_wrong is not None and one_wrong.status == "verified"
    assert one_wrong.explanation is not None
    assert [w["option"] for w in one_wrong.explanation["wrong"]] == [
        "Nectar from flowers",
        "Leaves",
    ]
    key_bad = ex.decide(got.explanation, proposed, reply([False, True, True, True], proposed))
    assert key_bad is not None and key_bad.status == "unsupported" and key_bad.tags == []
    assert ex.decide(got.explanation, proposed, reply([True, True], proposed)) is None  # unmarked
    extra = reply([True] * 4, []).model_copy(
        update={"claims": [ClaimMark(n=n, supported=True) for n in (1, 2, 3, 4, 9)]}
    )
    ok = ex.decide(got.explanation, proposed, extra)
    assert (
        ok is not None and ok.status == "verified"
    )  # a claim number that does not exist is ignored
    none_agreed = ex.decide(got.explanation, proposed, reply([True] * 4, []))
    assert none_agreed is not None and none_agreed.tags == []


def test_a_trap_name_is_kept_only_where_the_checker_picked_the_same_one() -> None:
    item = items()["bees-mcq-1"]
    got = ex.check(good_mcq(), item, PASSAGE)
    assert got.explanation is not None
    disagree = {2: "word_match", 3: "opposite", 4: "outside_knowledge"}
    d = ex.decide(got.explanation, [], reply([True] * 4, [], picks=disagree))
    assert d is not None and d.explanation is not None and d.status == "verified"
    shown = [(w["option"], ex.shown_trap(w)) for w in d.explanation["wrong"]]
    assert [t for _, t in shown] == ["word_match", None, "outside_knowledge"]
    assert [w["trap_proposed"] for w in d.explanation["wrong"]][1] == "not_stated"
    assert all(w["trap_checked"] for w in d.explanation["wrong"])
    assert d.marks and any(m.get("trap_picked") for m in d.marks)
    # a missing pick, or a name outside the closed list, means the reply is unusable
    assert ex.decide(got.explanation, [], reply([True] * 4, [], picks={2: "word_match"})) is None
    bad = {2: "word_match", 3: "made_up", 4: "outside_knowledge"}
    assert ex.decide(got.explanation, [], reply([True] * 4, [], picks=bad)) is None


def test_the_fingerprints_ignore_the_review_status_but_not_the_question() -> None:
    a = items()["bees-mcq-1"]
    assert ex.item_sha256(a) == ex.item_sha256(a.model_copy(update={"status": "approved"}))
    assert ex.item_sha256(a) != ex.item_sha256(a.model_copy(update={"stem": "What do bees drink?"}))


# --- a real database ---


@pytest.fixture
def conn(database_url: str) -> Iterator[psycopg.Connection[object]]:
    with psycopg.connect(database_url) as c:
        c.execute("delete from reading_items where text_slug='bees'")
        c.commit()
        yield c
        c.execute("delete from reading_items where text_slug='bees'")
        c.commit()


def seed(conn: psycopg.Connection[Any], statuses: dict[str, str]) -> None:
    from app.reading.generate import build

    kept, _ = build("bees", PASSAGE, generated())
    store(conn, "bees", sha256(PASSAGE), kept, [], NOW)
    for item_id, status in statuses.items():
        conn.execute("update reading_items set status=%s where id=%s", (status, item_id))
    conn.commit()


def row(conn: psycopg.Connection[Any], item_id: str) -> tuple[Any, ...]:
    got = conn.execute(
        "select status,explanation,tags_proposed,tags,problems,model,checker_model "
        "from reading_explanations where item_id=%s",
        (item_id,),
    ).fetchone()
    assert got is not None
    result: tuple[Any, ...] = tuple(got)
    return result


def test_generation_covers_verified_and_approved_questions_once_per_version(conn) -> None:  # type: ignore[no-untyped-def]
    seed(conn, {"bees-mcq-1": "verified", "bees-tfng-1": "approved", "bees-tfng-2": "needs_review"})
    asked: list[str] = []

    async def gen(system: str, text: str) -> ExplainOut | None:
        asked.append(text)
        item_id = "mcq" if "Multiple choice" in text else "tfng"
        if item_id == "mcq":
            return good_mcq()
        return ExplainOut.model_validate(
            {
                "key": {
                    "why_vi": WHY,
                    "quotes": ["A single colony can hold up to sixty thousand bees."],
                },
                "tags": ["scan_detail"],
            }
        )

    spent = {"usd": 0.0}
    args = (
        conn,
        {"bees": PASSAGE},
        gen,
        ex.DEFAULT_STATUSES,
        lambda: spent["usd"],
        1.0,
        lambda: "m",
        NOW,
    )
    first = asyncio.run(ex.generate_batch(*args))
    assert first == {"generated": 2, "dropped": 0, "no_reply": 0, "stopped_by_cost": 0}
    assert len(asked) == 2  # the needs_review question was not asked about
    assert row(conn, "bees-mcq-1")[0] == "generated" and row(conn, "bees-mcq-1")[5] == "m"
    again = asyncio.run(ex.generate_batch(*args))
    assert (
        again["generated"] == 0 and len(asked) == 2
    )  # the same passage and question: nothing to do
    # an edited question is explained again; a changed review status is not
    conn.execute("update reading_items set status='approved' where id='bees-mcq-1'")
    conn.commit()
    assert asyncio.run(ex.generate_batch(*args))["generated"] == 0
    edited = ex.item_sha256(items()["bees-mcq-1"].model_copy(update={"stem": "Changed stem here?"}))
    conn.execute(
        "update reading_explanations set item_sha256=%s where item_id='bees-mcq-1'", (edited,)
    )
    conn.commit()
    assert asyncio.run(ex.generate_batch(*args))["generated"] == 1
    # an edited passage waits for new questions
    stale = asyncio.run(
        ex.generate_batch(
            conn,
            {"bees": PASSAGE + " More."},
            gen,
            ex.DEFAULT_STATUSES,
            lambda: 0.0,
            1.0,
            lambda: "m",
            NOW,
        )
    )
    assert stale["generated"] == 0 and stale["dropped"] == 0


def test_a_question_that_fails_the_code_checks_is_stored_dropped_with_its_problems(conn) -> None:  # type: ignore[no-untyped-def]
    seed(conn, {"bees-mcq-1": "verified"})

    async def gen(system: str, text: str) -> ExplainOut | None:
        return good_mcq(key={"why_vi": WHY, "quotes": ["Bees live on the moon."]})

    counts = asyncio.run(
        ex.generate_batch(
            conn, {"bees": PASSAGE}, gen, ["verified"], lambda: 0.0, 1.0, lambda: "m", NOW
        )
    )
    assert counts["dropped"] == 1
    status, explanation, proposed, tags, problems, *_ = row(conn, "bees-mcq-1")
    assert status == "dropped" and explanation is None and tags == []
    assert proposed == ["scan_detail", "paraphrase"]  # kept for diagnosis
    assert any("not in the passage" in p for p in problems)

    # a dropped explanation is never sent to the checker
    async def ask(system: str, text: str) -> CheckReply | None:
        raise AssertionError("no check for a dropped explanation")

    nothing = asyncio.run(ex.check_batch(conn, {"bees": PASSAGE}, ask, 10, lambda: "c", NOW))
    assert nothing == {"verified": 0, "unsupported": 0, "no_reply": 0, "stale": 0}


def test_the_cost_cap_stops_the_run_and_an_unanswered_call_is_tried_again(conn) -> None:  # type: ignore[no-untyped-def]
    seed(conn, {"bees-mcq-1": "verified", "bees-tfng-1": "verified"})
    calls = {"n": 0}

    async def gen(system: str, text: str) -> ExplainOut | None:
        calls["n"] += 1
        return None if calls["n"] == 1 else good_mcq()

    paid = {"usd": 0.0}

    def spent() -> float:
        return paid["usd"]

    first = asyncio.run(
        ex.generate_batch(conn, {"bees": PASSAGE}, gen, ["verified"], spent, 1.0, lambda: "m", NOW)
    )
    # the multiple-choice call got no reply (no row, tried again later); the true/false one got an
    # explanation that does not match its evidence, so it is stored dropped
    assert first == {"generated": 0, "dropped": 1, "no_reply": 1, "stopped_by_cost": 0}
    assert calls["n"] == 2
    assert conn.execute("select item_id,status from reading_explanations").fetchall() == [
        ("bees-tfng-1", "dropped")
    ]
    paid["usd"] = 5.0
    calls["n"] = 0
    capped = asyncio.run(
        ex.generate_batch(conn, {"bees": PASSAGE}, gen, ["verified"], spent, 1.0, lambda: "m", NOW)
    )
    assert capped["stopped_by_cost"] == 1 and calls["n"] == 0
    calls["n"] = 1  # the next call is answered
    limited = asyncio.run(
        ex.generate_batch(
            conn, {"bees": PASSAGE}, gen, ["verified"], lambda: 0.0, 1.0, lambda: "m", NOW, limit=1
        )
    )
    assert limited == {"generated": 1, "dropped": 0, "no_reply": 0, "stopped_by_cost": 0}


def test_the_check_marks_each_claim_stores_agreed_tags_and_retries_an_unusable_reply(conn) -> None:  # type: ignore[no-untyped-def]
    seed(conn, {"bees-mcq-1": "verified"})

    async def gen(system: str, text: str) -> ExplainOut | None:
        return good_mcq()

    asyncio.run(
        ex.generate_batch(
            conn, {"bees": PASSAGE}, gen, ["verified"], lambda: 0.0, 1.0, lambda: "m", NOW
        )
    )
    seen: list[str] = []
    replies: list[CheckReply | None] = [
        None,
        reply([True, True, False, True], ["paraphrase", "main_idea"]),
    ]

    async def ask(system: str, text: str) -> CheckReply | None:
        seen.append(text)
        return replies.pop(0)

    first = asyncio.run(ex.check_batch(conn, {"bees": PASSAGE}, ask, 5, lambda: "ernie", NOW))
    assert first["no_reply"] == 1 and row(conn, "bees-mcq-1")[0] == "generated"  # tried again later
    second = asyncio.run(ex.check_batch(conn, {"bees": PASSAGE}, ask, 5, lambda: "ernie", NOW))
    assert second["verified"] == 1
    status, explanation, _, tags, _, model, checker = row(conn, "bees-mcq-1")
    assert status == "verified" and checker == "ernie" and model == "m"
    assert tags == ["paraphrase"] and [w["option"] for w in explanation["wrong"]] == [
        "Nectar from flowers",
        "Leaves",
    ]
    picked = conn.execute("select tags_picked,claims from reading_explanations").fetchone()
    assert picked is not None and picked[0] == ["main_idea", "paraphrase"] and len(picked[1]) == 4
    assert "(KEY)" not in seen[0] and "Claims to check" in seen[0]
    # a verified explanation is not asked about again
    third = asyncio.run(ex.check_batch(conn, {"bees": PASSAGE}, ask, 5, lambda: "ernie", NOW))
    assert third == {"verified": 0, "unsupported": 0, "no_reply": 0, "stale": 0}


def test_the_check_respects_its_daily_limit_and_skips_what_went_stale(conn) -> None:  # type: ignore[no-untyped-def]
    seed(conn, {"bees-mcq-1": "verified", "bees-tfng-1": "verified"})

    async def gen(system: str, text: str) -> ExplainOut | None:
        if "Multiple choice" in text:
            return good_mcq()
        return ExplainOut.model_validate(
            {
                "key": {
                    "why_vi": WHY,
                    "quotes": ["A single colony can hold up to sixty thousand bees."],
                },
                "tags": ["scan_detail"],
            }
        )

    asyncio.run(
        ex.generate_batch(
            conn, {"bees": PASSAGE}, gen, ["verified"], lambda: 0.0, 1.0, lambda: "m", NOW
        )
    )

    async def ask(system: str, text: str) -> CheckReply | None:
        return reply([True] * 4, ["scan_detail"])

    one = asyncio.run(ex.check_batch(conn, {"bees": PASSAGE}, ask, 1, lambda: "c", NOW))
    assert one == {"verified": 1, "unsupported": 0, "no_reply": 0, "stale": 0}
    stale = asyncio.run(
        ex.check_batch(conn, {"bees": PASSAGE + " Edited."}, ask, 5, lambda: "c", NOW)
    )
    assert stale == {"verified": 0, "unsupported": 0, "no_reply": 0, "stale": 1}
    assert ex.status_counts(conn)  # a readable summary


def test_explanations_travel_as_one_file_per_text_and_a_newer_check_reaches_a_waiting_row(
    conn: psycopg.Connection[Any], tmp_path: Path
) -> None:
    seed(conn, {"bees-mcq-1": "verified", "bees-tfng-1": "verified"})

    async def gen(system: str, text: str) -> ExplainOut | None:
        return good_mcq()

    asyncio.run(
        ex.generate_batch(
            conn, {"bees": PASSAGE}, gen, ["verified"], lambda: 0.0, 1.0, lambda: "m", NOW
        )
    )
    waiting = conn.execute(
        "select item_id,status from reading_explanations order by item_id"
    ).fetchall()
    assert waiting == [("bees-mcq-1", "generated"), ("bees-tfng-1", "dropped")]
    assert ex.export(conn, tmp_path) == 2
    assert [p.name for p in tmp_path.glob("*.yaml")] == ["bees.yaml"]  # one file per text

    # the other machine checks the multiple-choice explanation and exports again
    async def ask(system: str, text: str) -> CheckReply | None:
        return reply([True, True, False, True], ["paraphrase"])

    asyncio.run(ex.check_batch(conn, {"bees": PASSAGE}, ask, 5, lambda: "ernie", NOW))
    checked_dir = tmp_path / "checked"
    assert ex.export(conn, checked_dir) == 2
    before = row(conn, "bees-mcq-1")
    # this machine still has the waiting row: the newer check reaches it, nothing else changes
    conn.execute(
        "update reading_explanations set status='generated', explanation=%s, tags='[]', "
        "tags_picked=null, claims=null, checker_model=null, checked_at=null "
        "where item_id='bees-mcq-1'",
        (psycopg.types.json.Jsonb(before[1]),),
    )
    conn.commit()
    counts = ex.import_(conn, checked_dir)
    assert counts == {"added": 0, "updated": 1, "kept": 1, "skipped": 0}
    assert row(conn, "bees-mcq-1")[0] == "verified" and row(conn, "bees-mcq-1")[3] == ["paraphrase"]
    # importing again changes nothing; an empty database gets every row; unknown ones are skipped
    assert ex.import_(conn, checked_dir) == {"added": 0, "updated": 0, "kept": 2, "skipped": 0}
    conn.execute("delete from reading_explanations")
    conn.commit()
    assert ex.import_(conn, checked_dir) == {"added": 2, "updated": 0, "kept": 0, "skipped": 0}
    assert row(conn, "bees-mcq-1")[:2] == before[:2] and row(conn, "bees-mcq-1")[6] == "ernie"
    conn.execute("delete from reading_items where id='bees-tfng-1'")  # cascades its explanation
    conn.execute("delete from reading_explanations")
    conn.commit()
    assert ex.import_(conn, checked_dir) == {"added": 1, "updated": 0, "kept": 0, "skipped": 1}


def test_the_routing_loads_and_the_checker_uses_the_task_free_models_are_approved_for() -> None:
    from app.llm.gateway import FREE_MODEL_TASKS, VERIFY_TASKS, load_routing

    routing = load_routing()  # a broken YAML anchor would fail here
    assert ex.CHECK_TASK in FREE_MODEL_TASKS and ex.CHECK_TASK in VERIFY_TASKS
    assert ex.GENERATE_TASK not in FREE_MODEL_TASKS  # the generator is the paid family's task
    free = routing.tiers["free"]
    assert ex.GENERATE_TASK in free and ex.CHECK_TASK in free
    assert [r.family for r in free[ex.CHECK_TASK]] == [
        "ernie",
        "dots",
    ]  # never the generator's family
    assert [r.family for r in free[ex.GENERATE_TASK]] == ["deepseek"]


def test_retry_dropped_asks_again_only_where_code_dropped_the_explanation(
    conn: psycopg.Connection[Any],
) -> None:
    seed(conn, {"bees-mcq-1": "verified"})
    bad = good_mcq(key={"why_vi": WHY, "quotes": ["Bees live on the moon."]})
    answers = [bad, good_mcq()]

    async def gen(system: str, text: str) -> ExplainOut | None:
        return answers.pop(0)

    args = (conn, {"bees": PASSAGE}, gen, ["verified"], lambda: 0.0, 1.0, lambda: "m", NOW)
    assert asyncio.run(ex.generate_batch(*args))["dropped"] == 1
    assert ex.pending_generation(conn, {"bees": PASSAGE}, ["verified"]) == []  # not asked again
    assert (
        len(ex.pending_generation(conn, {"bees": PASSAGE}, ["verified"], retry_dropped=True)) == 1
    )
    again = asyncio.run(ex.generate_batch(*args, limit=0, retry_dropped=True))
    assert again["generated"] == 1 and row(conn, "bees-mcq-1")[0] == "generated"
    # a question that now has a good explanation is not asked about again, even with the flag
    assert ex.pending_generation(conn, {"bees": PASSAGE}, ["verified"], retry_dropped=True) == []
