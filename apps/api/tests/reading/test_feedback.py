"""Step 4.3g (plan CP4b, step 2): learner-facing explanations, trap codes, and the learner flag."""

from datetime import timedelta
from typing import Any, Literal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

from app.api import listening_practice as listening_routes
from app.reading.explain import item_sha256
from app.reading.feedback import StoredExplanation, build_feedback, code_trap
from app.reading.items import Completion, Headings, Mcq, Tfng, presented, to_presented
from app.reading.pipeline import sha256 as passage_sha256
from app.services.listening_passages import ListeningPassages
from app.services.listening_practice import ListeningPractice
from tests.listening.test_passages import FakeVoice
from tests.reading.test_generation import PASSAGE
from tests.reading.test_practice import NOW, env  # noqa: F401


def _tfng(key: Literal["true", "false", "not_given"] = "true") -> Tfng:
    return Tfng(
        id="bees-tfng-1",
        text="bees",
        skill="detail",
        statement="A colony can hold sixty thousand bees.",
        key=key,
        evidence=("A single colony can hold up to sixty thousand bees.",),
        status="approved",
    )


def _completion() -> Completion:
    return Completion(
        id="bees-comp-1",
        text="bees",
        skill="detail",
        sentence="In winter the bees eat ___.",
        accepted=("stored honey",),
        max_words=2,
        evidence=("In winter they eat stored honey to keep warm.",),
        status="approved",
    )


def _mcq() -> Mcq:
    return Mcq(
        id="bees-mcq-1",
        text="bees",
        skill="detail",
        stem="What do bees eat in winter?",
        options=("Nectar from flowers", "Stored honey", "Pollen", "Leaves"),
        key=1,
        evidence=("In winter they eat stored honey to keep warm.",),
        status="approved",
    )


def _headings() -> Headings:
    return Headings(
        id="bees-headings-1",
        text="bees",
        skill="main_idea",
        headings=(
            "Life in a colony",
            "Making honey",
            "Surviving winter",
            "Bee dances",
            "Enemies of bees",
        ),
        key={0: 0, 1: 1, 2: 2},
        evidence=(),
        status="approved",
    )


def _verified(item: Any, explanation: dict[str, Any], **overrides: Any) -> StoredExplanation:
    data: dict[str, Any] = {
        "status": "verified",
        "passage_sha256": passage_sha256(PASSAGE),
        "item_sha256": item_sha256(item),
        "explanation": explanation,
        "flagged": False,
    }
    data.update(overrides)
    return StoredExplanation(**data)


# --- Pure unit tests ---


def test_code_trap_covers_tfng_pairs_completion_and_heading_swaps() -> None:
    assert code_trap(_tfng("true"), "TRUE", True) is None
    assert code_trap(_tfng("true"), "FALSE", False) == "false_for_true"
    assert code_trap(_tfng("true"), "NOT GIVEN", False) == "not_given_for_true"
    assert code_trap(_tfng("false"), "TRUE", False) == "true_for_false"
    assert code_trap(_tfng("not_given"), "FALSE", False) == "false_for_not_given"
    assert code_trap(_tfng("not_given"), "TRUE", False) == "true_for_not_given"
    assert code_trap(_tfng("false"), "NOT GIVEN", False) == "not_given_for_false"
    assert code_trap(_tfng("true"), "", False) is None
    assert code_trap(_tfng("true"), "maybe", False) is None

    comp = _completion()
    assert code_trap(comp, "stored honey", True) is None
    assert code_trap(comp, "fresh stored honey", False) == "too_many_words"
    assert code_trap(comp, "stord honey", False) == "spelling"
    assert code_trap(comp, "storing honeys", False) == "wrong_form"
    assert code_trap(comp, "water", False) == "other"

    hd = _headings()
    assert code_trap(hd, {0: 0, 1: 1, 2: 2}, True) is None
    # Swapped paragraph 0 with paragraph 1's heading (stored index 1 is used) -> wrong_part.
    assert code_trap(hd, {0: 1, 1: 1, 2: 2}, False) == "wrong_part"
    # Picked an unused heading (stored index 3) -> None (comes from checked explanation if any).
    assert code_trap(hd, {0: 3, 1: 1, 2: 2}, False) is None


def test_build_feedback_gates_status_fingerprints_flag_and_trap_checked() -> None:
    mcq = _mcq()
    exp = {
        "key": {
            "why_vi": "Bài đọc nêu rõ mùa đông ong ăn mật dự trữ.",
            "quotes": ["In winter they eat stored honey to keep warm."],
        },
        "wrong": [
            {
                "index": 0,
                "option": "Nectar from flowers",
                "trap": "wrong_part",
                "trap_checked": True,
                "why_vi": "Mật hoa là thứ ong thu thập, không phải thức ăn mùa đông.",
                "quotes": ["Worker bees collect nectar from flowers."],
            },
            {
                "index": 2,
                "option": "Pollen",
                "trap": "not_stated",
                "trap_checked": False,  # made before part 3: trap name must NOT be shown
                "why_vi": "Bài đọc không nói ong ăn phấn hoa vào mùa đông.",
                "quotes": [],
            },
            {
                "index": 3,
                "option": "Leaves",
                "trap": None,  # checker disagreed: trap removed
                "trap_checked": True,
                "why_vi": "Bài đọc không nhắc tới lá cây.",
                "quotes": [],
            },
        ],
    }

    # Unverified, stale, or flagged rows never produce an explanation.
    for overrides in (
        {"status": "generated"},
        {"status": "dropped"},
        {"status": "unsupported"},
        {"passage_sha256": "0" * 64},
        {"item_sha256": "0" * 64},
        {"flagged": True},
    ):
        fb = build_feedback(mcq, PASSAGE, 0, False, _verified(mcq, exp, **overrides))
        assert fb.explanation is None
        assert fb.trap is None

    # Wrong MCQ with a trap_checked=True option: shown in shuffled order with trap kept.
    fb_wrong = build_feedback(mcq, PASSAGE, 0, False, _verified(mcq, exp))
    assert fb_wrong.trap == "wrong_part"
    assert fb_wrong.explanation is not None
    shown_0 = to_presented(mcq, 0)
    assert isinstance(shown_0, int)
    assert fb_wrong.explanation["chosen"] == {
        "option": f"{'ABCD'[shown_0]}. Nectar from flowers",
        "trap": "wrong_part",
        "why_vi": "Mật hoa là thứ ong thu thập, không phải thức ăn mùa đông.",
        "quotes": ["Worker bees collect nectar from flowers."],
    }
    # Remaining wrong options are sorted in shown order, with unchecked traps nulled out.
    others = fb_wrong.explanation["others"]
    assert len(others) == 2
    assert [o["option"][0] for o in others] == sorted(o["option"][0] for o in others)
    assert all(o["trap"] is None for o in others)

    # Wrong MCQ choosing the trap_checked=False option: explanation text kept, trap hidden!
    fb_unchecked = build_feedback(mcq, PASSAGE, 2, False, _verified(mcq, exp))
    assert fb_unchecked.trap is None
    assert fb_unchecked.explanation is not None
    assert fb_unchecked.explanation["chosen"]["trap"] is None
    assert "phấn hoa" in fb_unchecked.explanation["chosen"]["why_vi"]

    # Right MCQ: no trap, chosen is None, all 3 wrong options in others in shown order.
    fb_right = build_feedback(mcq, PASSAGE, 1, True, _verified(mcq, exp))
    assert fb_right.trap is None
    assert fb_right.explanation is not None
    assert fb_right.explanation["chosen"] is None
    assert len(fb_right.explanation["others"]) == 3
    assert [o["option"][0] for o in fb_right.explanation["others"]] == sorted(
        o["option"][0] for o in fb_right.explanation["others"]
    )


def test_build_feedback_tfng_keeps_code_trap_even_when_explanation_is_flagged() -> None:
    tfng = _tfng("true")
    exp = {
        "key": {
            "why_vi": "Bài đọc nêu rõ một đàn ong có thể chứa tới 60.000 con.",
            "quotes": ["A single colony can hold up to sixty thousand bees."],
        },
        "wrong": [],
    }
    fb = build_feedback(tfng, PASSAGE, "FALSE", False, _verified(tfng, exp, flagged=True))
    assert fb.explanation is None
    assert fb.trap == "false_for_true"


def test_build_feedback_headings_handles_unused_heading_and_swapped_heading() -> None:
    hd = _headings()
    exp = {
        "key": {
            "why_vi": "Đoạn 1 nói về đàn ong, đoạn 2 về làm mật, đoạn 3 về mùa đông.",
            "quotes": ["A single colony can hold up to sixty thousand bees."],
        },
        "wrong": [
            {
                "index": 3,
                "option": "Bee dances",
                "trap": "word_match",
                "trap_checked": True,
                "why_vi": "Bài đọc không nói về điệu nhảy của ong.",
                "quotes": [],
            },
            {
                "index": 4,
                "option": "Enemies of bees",
                "trap": "detail_not_main",
                "trap_checked": True,
                "why_vi": "Bài đọc không nói về kẻ thù của ong.",
                "quotes": [],
            },
        ],
    }
    # Picked an unused heading (stored index 3) for paragraph 0.
    fb = build_feedback(hd, PASSAGE, {0: 3, 1: 1, 2: 2}, False, _verified(hd, exp))
    assert fb.trap == "word_match"
    assert fb.explanation is not None
    shown_3 = presented(hd).headings.index("Bee dances") + 1
    assert fb.explanation["chosen"]["option"] == f"{shown_3}. Bee dances"
    assert len(fb.explanation["others"]) == 1
    assert fb.explanation["others"][0]["trap"] == "detail_not_main"

    # Swapped paragraph 0 with paragraph 1's heading (stored index 1) -> code's wrong_part.
    fb_swap = build_feedback(hd, PASSAGE, {0: 1, 1: 1, 2: 2}, False, _verified(hd, exp))
    assert fb_swap.trap == "wrong_part"
    assert fb_swap.explanation is not None
    assert fb_swap.explanation["chosen"] is None
    assert len(fb_swap.explanation["others"]) == 2

    fb_mixed = build_feedback(hd, PASSAGE, {0: 3, 1: 2, 2: 2}, False, _verified(hd, exp))
    assert fb_mixed.trap == "wrong_part"
    assert fb_mixed.explanation is not None
    assert fb_mixed.explanation["chosen"] is None


# --- Real-DB API tests ---


def _seed_explanations(env: dict[str, Any]) -> None:  # noqa: F811
    with env["pool"].connection() as conn:
        items = {
            r[0]: r[1]
            for r in conn.execute(
                "select id, item from reading_items where text_slug='bees'"
            ).fetchall()
        }
        p_sha = passage_sha256(PASSAGE)
        from pydantic import TypeAdapter

        from app.reading.items import Item

        ta: TypeAdapter[Any] = TypeAdapter(Item)
        mcq = ta.validate_python(items["bees-mcq-1"])
        tfng = ta.validate_python(items["bees-tfng-1"])

        mcq_exp = {
            "key": {
                "why_vi": "Bài đọc nêu rằng vào mùa đông ong ăn mật đã dự trữ.",
                "quotes": ["In winter they eat stored honey to keep warm."],
            },
            "wrong": [
                {
                    "index": 0,
                    "option": "Nectar from flowers",
                    "trap": "wrong_part",
                    "trap_checked": True,
                    "why_vi": "Mật hoa là thứ ong thu thập, không phải thức ăn mùa đông.",
                    "quotes": ["Worker bees collect nectar from flowers."],
                },
                {
                    "index": 2,
                    "option": "Pollen",
                    "trap": "not_stated",
                    "trap_checked": False,
                    "why_vi": "Bài đọc không nói ong ăn phấn hoa vào mùa đông.",
                    "quotes": [],
                },
            ],
        }
        tfng_exp = {
            "key": {
                "why_vi": "Bài đọc nói một đàn ong có thể lên tới 60.000 con.",
                "quotes": ["A single colony can hold up to sixty thousand bees."],
            },
            "wrong": [],
        }
        conn.execute(
            "insert into reading_explanations(item_id,passage_sha256,item_sha256,status,"
            "explanation,model,checker_model,generated_at,checked_at) "
            "values (%s,%s,%s,'verified',%s,'deepseek','ernie',%s,%s)",
            ("bees-mcq-1", p_sha, item_sha256(mcq), Jsonb(mcq_exp), NOW, NOW),
        )
        # TFNG row left as `generated` (not verified) -> must NOT be shown to learners.
        conn.execute(
            "insert into reading_explanations(item_id,passage_sha256,item_sha256,status,"
            "explanation,model,generated_at) "
            "values (%s,%s,%s,'generated',%s,'deepseek',%s)",
            ("bees-tfng-1", p_sha, item_sha256(tfng), Jsonb(tfng_exp), NOW),
        )
        conn.commit()


def test_practice_and_flag_show_verified_only_record_trap_and_hide_per_learner(
    env: dict[str, Any],  # noqa: F811
) -> None:
    _seed_explanations(env)
    c, learner, pool = env["client"], env["learner"], env["pool"]

    # Wrong MCQ (shown index 1 = stored index 0 "Nectar from flowers"): verified explanation + trap.
    wrong = c.post(
        "/reading/items/bees-mcq-1/answer", json={"learner_id": learner, "answer": 1}
    ).json()
    assert wrong["correct"] is False
    assert wrong["trap"] == "wrong_part"
    assert wrong["explanation"]["chosen"]["option"] == "B. Nectar from flowers"
    assert wrong["explanation"]["chosen"]["trap"] == "wrong_part"
    assert wrong["explanation"]["others"] == [
        {
            "option": "C. Pollen",
            "trap": None,  # trap_checked was False
            "why_vi": "Bài đọc không nói ong ăn phấn hoa vào mùa đông.",
            "quotes": [],
        }
    ]

    # Wrong TFNG: explanation is `generated` (not shown), but code's trap is returned and recorded.
    wrong_tfng = c.post(
        "/reading/items/bees-tfng-1/answer", json={"learner_id": learner, "answer": "FALSE"}
    ).json()
    assert wrong_tfng["correct"] is False
    assert wrong_tfng["trap"] == "false_for_true"
    assert wrong_tfng["explanation"] is None

    with pool.connection() as conn:
        traps = conn.execute(
            "select item_id, trap from reading_answers where learner_id=%s order by id",
            (learner,),
        ).fetchall()
    assert traps == [("bees-mcq-1", "wrong_part"), ("bees-tfng-1", "false_for_true")]

    # Flagging hides the explanation for this learner (idempotent) but NOT for another learner.
    flagged = c.post(
        "/reading/items/bees-mcq-1/explanation-flag",
        json={"learner_id": learner, "reason": "Không rõ ý"},
    )
    assert flagged.status_code == 200
    assert flagged.json() == {"item_id": "bees-mcq-1", "flagged": True}
    # A retry does not overwrite the original feedback.
    assert (
        c.post(
            "/reading/items/bees-mcq-1/explanation-flag",
            json={"learner_id": learner},
        ).status_code
        == 200
    )
    with pool.connection() as conn:
        reasons = conn.execute(
            "select reason from reading_explanation_flags where learner_id=%s and item_id=%s",
            (learner, "bees-mcq-1"),
        ).fetchall()
    assert reasons == [("Không rõ ý",)]

    after_flag = c.post(
        "/reading/items/bees-mcq-1/answer", json={"learner_id": learner, "answer": 1}
    ).json()
    assert after_flag["explanation"] is None
    assert after_flag["trap"] is None

    # Another learner still sees the verified explanation.
    with pool.connection() as conn:
        other_row = conn.execute(
            "insert into learners(display_name) values ('R2') returning id::text"
        ).fetchone()
        assert other_row is not None
        other = other_row[0]
        conn.commit()
    other_ans = c.post(
        "/reading/items/bees-mcq-1/answer", json={"learner_id": other, "answer": 0}
    ).json()
    assert other_ans["correct"] is True
    assert other_ans["explanation"] is not None
    assert other_ans["explanation"]["chosen"] is None
    assert len(other_ans["explanation"]["others"]) == 2

    # Unknown learner or unknown item -> 404.
    assert (
        c.post(
            "/reading/items/no-such-item/explanation-flag", json={"learner_id": learner}
        ).status_code
        == 404
    )
    assert (
        c.post(
            "/reading/items/bees-mcq-1/explanation-flag",
            json={"learner_id": "00000000-0000-4000-8000-000000000999"},
        ).status_code
        == 404
    )


def test_timed_test_and_listening_passage_return_explanations_and_record_traps(
    env: dict[str, Any],  # noqa: F811
) -> None:
    _seed_explanations(env)
    c, learner, pool = env["client"], env["learner"], env["pool"]

    # Timed Reading test: blank MCQ still gets key + others explanation (no trap, no chosen).
    started = c.post("/reading/texts/bees/tests", json={"learner_id": learner}).json()
    res = c.post(
        f"/reading/tests/{started['test_id']}/submit",
        json={
            "learner_id": learner,
            "answers": {
                "bees-tfng-1": {"answer": "NOT GIVEN", "at_seconds": 30},
            },
        },
    ).json()
    by_id = {x["id"]: x for x in res["items"]}
    assert by_id["bees-tfng-1"]["trap"] == "not_given_for_true"
    assert by_id["bees-tfng-1"]["explanation"] is None
    assert by_id["bees-mcq-1"]["answer"] is None
    assert by_id["bees-mcq-1"]["trap"] is None
    assert by_id["bees-mcq-1"]["explanation"]["chosen"] is None
    assert len(by_id["bees-mcq-1"]["explanation"]["others"]) == 2

    # Whole-passage Listening submit: returns verified explanation and records trap.
    listening = ListeningPractice(lambda: pool, env["practice"].texts_dir, None)
    passages = ListeningPassages(env["practice"], FakeVoice(), lambda: NOW + timedelta(minutes=1))  # type: ignore[arg-type]
    app = FastAPI()
    app.include_router(listening_routes.create_router(listening, passages))
    lc = TestClient(app)
    l_out = lc.post(
        "/listening/passages/bees/submit",
        json={"learner_id": learner, "answers": {"bees-mcq-1": 1, "bees-tfng-1": "FALSE"}},
    ).json()
    l_by_id = {x["id"]: x for x in l_out["items"]}
    assert l_by_id["bees-mcq-1"]["trap"] == "wrong_part"
    assert l_by_id["bees-mcq-1"]["explanation"]["chosen"]["option"] == "B. Nectar from flowers"
    assert l_by_id["bees-tfng-1"]["trap"] == "false_for_true"
    assert l_by_id["bees-tfng-1"]["explanation"] is None

    with pool.connection() as conn:
        l_traps = conn.execute(
            "select item_id, trap from listening_answers where learner_id=%s order by id",
            (learner,),
        ).fetchall()
    assert l_traps == [("bees-tfng-1", "false_for_true"), ("bees-mcq-1", "wrong_part")]


def test_withdrawn_question_keeps_its_timed_grade_without_explanation(
    env: dict[str, Any],  # noqa: F811
) -> None:
    _seed_explanations(env)
    c, learner, pool = env["client"], env["learner"], env["pool"]
    started = c.post("/reading/texts/bees/tests", json={"learner_id": learner}).json()
    assert all("explanation" not in item for item in started["items"])
    with pool.connection() as conn:
        conn.execute("update reading_items set status='verified' where id='bees-mcq-1'")

    response = c.post(
        f"/reading/tests/{started['test_id']}/submit",
        json={
            "learner_id": learner,
            "answers": {"bees-mcq-1": {"answer": 0, "at_seconds": 30}},
        },
    )
    assert response.status_code == 200
    mcq = next(item for item in response.json()["items"] if item["id"] == "bees-mcq-1")
    assert mcq["correct"] is True
    assert mcq["explanation"] is None
    assert mcq["trap"] is None
    with pool.connection() as conn:
        assert not conn.execute(
            "select 1 from reading_answers where learner_id=%s", (learner,)
        ).fetchall()
