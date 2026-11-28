"""Step 5.8: the four criteria of a sitting as plain numbers, examples and the weakest answers."""

from typing import Any

import pytest

from app.speaking.criteria import build


def answer(
    ident: str,
    *,
    words: int = 40,
    seconds: float = 20.0,
    inside: int = 0,
    between: int = 0,
    long: int = 0,
    fillers: int = 0,
    run: int = 10,
    language: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": ident,
        "question_id": f"p1-{ident}",
        "part": 1,
        "text": f"Question {ident}?",
        "measures": {
            "words": words,
            "speaking_seconds": seconds,
            "pauses": {
                "count": inside + between,
                "inside_clause": inside,
                "between_clauses": between,
                "long": long,
            },
            "fillers": {"count": fillers},
            "longest_run": {"words": run},
        },
        "language": language,
    }


def lang(
    mtld: float | None = None,
    beyond: float = 0.1,
    unknown: float = 0.02,
    words: int = 40,
    repeats: int = 0,
    hints: list[str] | None = None,
    repeated: int = 0,
) -> dict[str, Any]:
    return {
        "skipped": None,
        "guard": {},
        "repeats": [{"text": "x"}] * repeats,
        "vocabulary": {
            "words": words,
            "mtld": mtld,
            "beyond_b1_share": beyond,
            "unknown_share": unknown,
            "repeated": [{"word": "phone", "count": repeated}] if repeated else [],
        },
        "hints": None if hints is None else [{"kind": k} for k in hints],
    }


def test_fluency_is_pooled_from_counts_over_time_not_averaged_per_answer() -> None:
    out = build(
        [
            answer("a", words=40, seconds=20, inside=4, between=2, long=1, fillers=2, run=9),
            answer("b", words=80, seconds=60, inside=2, between=0, fillers=4, run=14),
        ]
    )["fluency"]
    assert out["speech_rate"] == 90.0  # 120 words in 80 s
    assert out["pauses_inside_per_minute"] == 4.5  # 6 pauses in 80 s
    assert out["pauses_between_per_minute"] == 1.5
    assert out["long_pauses"] == 1 and out["longest_run_words"] == 14
    assert out["fillers_per_100_words"] == 5.0


def test_what_cannot_be_measured_is_none_not_zero_and_nothing_is_a_band() -> None:
    empty = build([])
    assert empty["answers"] == 0 and empty["fluency"]["speech_rate"] is None
    assert empty["vocabulary"]["mtld"] is None and empty["grammar"]["hints_per_100_words"] is None
    assert empty["pronunciation"] is None
    one = build([answer("a")])  # no language checks at all
    assert one["fluency"]["repeats_per_100_words"] is None and one["vocabulary"]["mtld"] is None
    assert one["checked_answers"] == 0
    assert not {"band", "score", "grade", "level"} & set(one)
    skipped = build([answer("a", language={"skipped": "short"})])
    assert skipped["checked_answers"] == 0  # a short answer has no language numbers


def test_vocabulary_and_grammar_use_only_checked_answers_weighted_by_their_words() -> None:
    out = build(
        [
            answer(
                "a",
                words=40,
                language=lang(mtld=30, beyond=0.10, words=40, hints=["grammar", "ending"]),
            ),
            answer(
                "b",
                words=120,
                language=lang(mtld=60, beyond=0.20, words=120, hints=["grammar"] * 3),
            ),
            answer("c", words=15, seconds=5, language={"skipped": "short"}),
        ]
    )
    assert out["checked_answers"] == 2
    v = out["vocabulary"]
    assert v["mtld"] == 52.5  # (30*40 + 60*120) / 160
    assert v["beyond_b1_share"] == pytest.approx(0.175)
    g = out["grammar"]  # 4 grammar hints and 1 ending in 160 words; endings kept apart
    assert g["hints_per_100_words"] == 2.5 and g["endings_per_100_words"] == 0.62
    # without LanguageTool there are no hints, but the vocabulary still counts
    bare = build([answer("a", language=lang(mtld=40, hints=None))])
    assert bare["grammar"]["hints_per_100_words"] is None and bare["vocabulary"]["mtld"] == 40


def test_repeats_per_100_words_come_from_checked_answers_only() -> None:
    out = build([answer("a", words=50, language=lang(repeats=2, words=50)), answer("b", words=50)])
    assert out["fluency"]["repeats_per_100_words"] == 4.0


def test_examples_are_the_answers_where_each_criterion_shows_most() -> None:
    out = build(
        [
            answer("a", inside=1, language=lang(hints=["grammar"])),
            answer("b", inside=5, between=1, language=lang(hints=["grammar"] * 3, repeated=4)),
            answer("c", inside=3, language=lang(hints=[], repeated=2)),
            answer("d", inside=3, language=lang(hints=["grammar"] * 3)),
            answer("e"),
        ]
    )["examples"]
    assert [e["id"] for e in out["fluency"]] == [
        "b",
        "c",
        "d",
    ]  # most pauses first; the earlier on a tie
    assert out["fluency"][0]["detail"] == "6 lần ngắt"
    assert [e["id"] for e in out["grammar"]] == ["b", "d", "a"]
    assert [e["id"] for e in out["vocabulary"]] == ["b", "c"]
    assert build([answer("z")])["examples"] == {"fluency": [], "vocabulary": [], "grammar": []}


def test_the_weakest_answer_is_chosen_by_one_stated_number_per_criterion() -> None:
    out = build(
        [
            answer("a", seconds=30, inside=3, language=lang(mtld=45, hints=["grammar"])),
            answer("b", seconds=30, inside=9, language=lang(mtld=20, hints=["grammar"] * 4)),
            answer(
                "c", seconds=5, inside=5, language=lang(mtld=None, hints=[])
            ),  # too short to pick
        ]
    )["weakest"]
    assert out["fluency"]["id"] == "b"
    assert out["fluency"]["detail"] == "18.0 lần ngắt trong mệnh đề mỗi phút"
    assert (
        out["vocabulary"]["id"] == "b"
        and out["vocabulary"]["detail"] == "đa dạng từ thấp nhất (20)"
    )
    assert out["grammar"]["id"] == "b" and out["grammar"]["detail"] == "10.0 gợi ý mỗi 100 từ"
    assert out["pronunciation"] is None


def test_the_vocabulary_pick_falls_back_to_repeated_words_and_nothing_comes_from_nothing() -> None:
    out = build([answer("a", language=lang(repeated=3)), answer("b", language=lang(repeated=5))])[
        "weakest"
    ]
    assert out["vocabulary"]["id"] == "b" and "5 lần" in out["vocabulary"]["detail"]
    none = build([answer("a", inside=0, language=lang(hints=[]))])["weakest"]
    assert none == {"fluency": None, "vocabulary": None, "grammar": None, "pronunciation": None}
