"""LLM feedback and corrections, checked by code (specs/writing/step-2.4.md); no model needed."""

from functools import cache
from typing import Any

import pytest

from app.writing.error_map import load_error_map
from app.writing.feedback import (
    SYSTEM,
    SYSTEM_TASK1,
    FeedbackOut,
    disagreement,
    error_criterion,
    overall_band,
    tool_measures,
    verify,
)
from app.writing.grammar import Issue
from app.writing.llm_corrections import CorrectionsOut, Sentence, corrections, unflagged
from tests.writing.test_grammar import MAP, nlp_and_annotator

ESSAY = (
    "Many people believe that public transport is the answer to traffic. "
    "In my opinion, the government should invest in buses and metro lines."
)


def criterion(*points: dict[str, Any], band: float = 6.0) -> dict[str, Any]:
    return {"band": band, "points": list(points)}


def point(*quotes: str, kind: str = "strength") -> dict[str, Any]:
    return {"kind": kind, "point_vi": "Bạn nêu quan điểm rõ ràng.", "quotes": list(quotes)}


def out(**overrides: dict[str, Any]) -> FeedbackOut:
    base = {c: criterion(point("the government should invest")) for c in ("tr", "cc", "lr", "gra")}
    return FeedbackOut.model_validate(base | overrides)


def test_quotes_must_be_in_the_essay_and_points_without_one_are_dropped() -> None:
    fb = verify(ESSAY, out(
        tr=criterion(
            point("public  transport is\nthe answer"),  # whitespace differs: still the essay's
            point("cars are terrible for cities", kind="issue"),  # not in the essay: dropped
        ),
        lr=criterion(point("In my opinion, the", "invest in")),  # second quote too short
    ))  # fmt: skip
    assert [p.quotes for p in fb.criteria["tr"]] == [("public transport is the answer",)]
    assert fb.criteria["lr"][0].quotes == ("In my opinion, the",)
    assert fb.dropped == 1 and (fb.quotes_checked, fb.quotes_kept) == (6, 4)
    curly = "Many people believe that public transport is the answer to traffic\u2019s growth."
    kept = verify(curly, out(tr=criterion(point("the answer to traffic's growth"))))
    assert kept.criteria["tr"][0].quotes == ("the answer to traffic's growth",)


def test_the_model_band_is_kept_out_of_the_shown_feedback() -> None:
    shown = verify(ESSAY, out()).to_json("deepseek-x")
    assert "band" not in str(shown) and shown["model"] == "deepseek-x"


@pytest.mark.parametrize(
    ("bands", "overall"),
    [
        ((6, 6, 6, 6.5), 6.0),
        ((6, 6, 6.5, 6.5), 6.5),
        ((6, 6.5, 6.5, 6.5), 6.5),
        ((6, 7, 7, 7), 7.0),
    ],
)
def test_overall_rounds_like_ielts(bands: tuple[float, ...], overall: float) -> None:
    # means 6.125 -> 6.0, 6.25 -> 6.5, 6.375 -> 6.5, 6.75 -> 7.0
    assert overall_band(bands) == overall


def test_disagreement_of_more_than_a_band_makes_the_range_uncertain() -> None:
    assert disagreement(5.5, 6.5, 7.0) is None  # middle 6.0: 1.0 apart is allowed
    assert disagreement(5.5, 6.5, 7.5) and "1 band" in str(disagreement(5.5, 6.5, 7.5))
    assert disagreement(5.5, 6.5, 4.5)


@cache
def annotator() -> Any:
    return nlp_and_annotator()[1]


def test_minimal_corrections_are_typed_and_rewrites_discarded() -> None:
    sents = [Sentence(0, "She go to school every day."), Sentence(30, "I like dogs.")]
    fixes = CorrectionsOut.model_validate({"fixes": [
        {"index": 0, "corrected": "She goes to school every day."},
        {"index": 1, "corrected": "Personally, I am extremely fond of all kinds of dogs."},
        {"index": 1, "corrected": "I like dogs."},  # a second answer for the same sentence: ignored
        {"index": 9, "corrected": "Out of range."},
    ]})  # fmt: skip
    issues, discarded = corrections(sents, fixes, annotator(), MAP, first_id=5)
    assert discarded == 1
    assert [(i.id, i.text, i.suggestion, i.errant_type, i.node, i.source, i.evidence)
            for i in issues] == [
        (5, "go", "goes", "R:VERB:SVA", "present-simple", "llm", False)
    ]  # fmt: skip
    assert issues[0].start == 4 and issues[0].sentence_start == 0


def test_only_sentences_the_tools_did_not_flag_are_sent() -> None:
    from app.writing.grammar import Issue

    flagged = [Issue(0, "s", 30, 31, 33, "x", "y", "GRAMMAR", "R", "m", None, None, None)]
    sents = [Sentence(0, "a b c."), Sentence(30, "d e f."), Sentence(60, "g h i.")]
    assert [s.start for s in unflagged(sents, flagged)] == [0, 60]


def test_the_shipped_error_map_is_used() -> None:
    assert load_error_map is not None and MAP.status in ("draft", "reviewed")


def test_a_grammar_error_repeated_under_lexical_resource_is_dropped_once() -> None:
    # The pattern seen live (14 Nov): the agreement error reported under both lr and gra.
    essay = (
        "I agree with this idea because plastic bags pollutes rivers and seas. "
        "Many animals dies after eating plastic. We should do a big effort to stop it."
    )
    gra = criterion(point("plastic bags pollutes rivers and seas",
                          "Many animals dies after eating plastic", kind="issue"))  # fmt: skip
    lr = criterion(
        point("plastic bags pollutes rivers", kind="issue"),  # inside a gra quote: a repeat
        point("do a big effort", kind="issue"),  # word choice: a genuine lr point
        point("Many animals dies after eating plastic"),  # a strength is never a repeat
    )
    tr = criterion(point("plastic bags pollutes rivers and seas", kind="issue"))  # other reason
    fb = verify(essay, out(gra=gra, lr=lr, tr=tr, cc=criterion(point("I agree with this"))))
    assert fb.duplicates == 1 and fb.dropped == 0
    assert [p.quotes for p in fb.criteria["lr"]] == [
        ("do a big effort",),
        ("Many animals dies after eating plastic",),
    ]
    assert len(fb.criteria["tr"]) == 1 and len(fb.criteria["gra"]) == 1
    assert verify(essay, out(gra=gra, lr=lr, tr=tr)).to_json("m")["duplicates"] == 1


def test_the_prompt_states_the_rules_the_code_cannot_check() -> None:
    for prompt_text in (SYSTEM, SYSTEM_TASK1):
        for rule in (
            "show exactly what its point says",
            "one criterion only",
            "punctuation belong to gra",
            "spelling and range of vocabulary belong to lr",
            "never praise text that contains an error",
            "lr_tool_errors",
            "gra_tool_errors",
        ):
            assert rule in prompt_text
        assert "articles and spelling belong to gra" not in prompt_text
    assert "matched_templates" in SYSTEM and "prompt_type" in SYSTEM


def _lt_issue(
    essay: str,
    target: str,
    *,
    category: str = "GRAMMAR",
    errant_type: str | None = "R:VERB:SVA",
    source: str = "languagetool",
    occurrence: int = 0,
) -> Issue:
    start = -1
    for _ in range(occurrence + 1):
        start = essay.index(target, start + 1)
    return Issue(
        id=0,
        sentence=essay,
        sentence_start=0,
        start=start,
        end=start + len(target),
        text=target,
        suggestion="fix",
        category=category,
        rule_id="R",
        message_en="m",
        errant_type=errant_type,
        node=None,
        explain_vi=None,
        source=source,
    )


def test_tool_errors_route_to_ielts_lr_and_gra_buckets_and_carry_guardrails() -> None:
    essay = "In the other hand, grovernments affect the effect of bags is big."
    issues = [
        _lt_issue(essay, "grovernments", category="TYPOS", errant_type="R:SPELL"),
        _lt_issue(essay, "affect", category="CONFUSED_WORDS", errant_type="R:LEX"),
        _lt_issue(essay, "effect", category="GRAMMAR", errant_type="R:MORPH"),
        _lt_issue(essay, "In", category="GRAMMAR", errant_type="R:PREP"),
        _lt_issue(essay, "is", category="GRAMMAR", errant_type="R:VERB:SVA"),
        _lt_issue(essay, ".", category="PUNCTUATION", errant_type="R:PUNCT"),
        _lt_issue(essay, "bags", category="GRAMMAR", errant_type="R:NOUN:NUM", source="llm"),
    ]
    assert [error_criterion(i) for i in issues[:6]] == ["lr", "lr", "lr", "gra", "gra", "gra"]
    m = tool_measures(
        {"words": 12, "sentences": 1, "paragraphs": 1, "linking_groups_used": 1, "complexity": {}},
        issues,
        prompt_type="opinion",
        guard={
            "templates": ["in this day and age"],
            "repeated_sentences": [],
            "off_topic": True,
        },
    )
    assert [e["text"] for e in m["lr_tool_errors"]] == ["grovernments", "affect", "effect"]
    assert [e["text"] for e in m["gra_tool_errors"]] == ["In", "is", "."]
    assert m["prompt_type"] == "opinion"
    assert m["matched_templates"] == ["in this day and age"]
    assert m["off_topic_warning"] is True
    assert "repeated_sentences" not in m
    # When LanguageTool did not run, tool error buckets are omitted rather than empty.
    no_lt = tool_measures({"words": 12}, None)
    assert "lr_tool_errors" not in no_lt and "gra_tool_errors" not in no_lt


def test_strength_quotes_overlapping_criterion_tool_errors_are_dropped() -> None:
    essay = (
        "In the other hand, grovernments should ban plastic bags. "
        "However, plastic bags is cheap and widely used in supermarkets. "
        "Reusable cloth bags last longer and protect rivers."
    )
    issues = [
        _lt_issue(essay, "In", category="GRAMMAR", errant_type="R:PREP"),
        _lt_issue(essay, "grovernments", category="TYPOS", errant_type="R:SPELL"),
        _lt_issue(essay, "is", category="GRAMMAR", errant_type="R:VERB:SVA"),
    ]
    fb = verify(
        essay,
        out(
            # CC: praising broken linker "In the other hand" is dropped; clean opener is kept.
            cc=criterion(
                point("In the other hand", kind="strength"),
                point("In the other hand, grovernments should ban plastic bags", kind="strength"),
                point(
                    "However, plastic bags is cheap and widely used in supermarkets",
                    kind="strength",
                ),
            ),
            # LR: praising a sentence with a misspelling is dropped; clean sentence is kept.
            lr=criterion(
                point("grovernments should ban plastic bags", kind="strength"),
                point("Reusable cloth bags last longer and protect rivers", kind="strength"),
            ),
            # GRA: praising an SVA error is dropped; an issue on the same quote stays;
            # a spelling-only slip in an LR category does not drop a GRA strength.
            gra=criterion(
                point("plastic bags is cheap and widely used", kind="strength"),
                point("plastic bags is cheap and widely used", kind="issue"),
                point("grovernments should ban plastic bags", kind="strength"),
            ),
            # TR: relevant ideas stay even when the quoted sentence has surface errors.
            tr=criterion(
                point("grovernments should ban plastic bags", kind="strength"),
            ),
        ),
        issues=issues,
    )
    assert [p.quotes for p in fb.criteria["cc"]] == [
        ("However, plastic bags is cheap and widely used in supermarkets",)
    ]
    assert [p.quotes for p in fb.criteria["lr"]] == [
        ("Reusable cloth bags last longer and protect rivers",)
    ]
    assert [(p.kind, p.quotes) for p in fb.criteria["gra"]] == [
        ("issue", ("plastic bags is cheap and widely used",)),
        ("strength", ("grovernments should ban plastic bags",)),
    ]
    assert len(fb.criteria["tr"]) == 1
    assert fb.flawed_strengths == 4 and fb.dropped == 0
    assert fb.to_json("m")["flawed_strengths"] == 4


def test_strength_keeps_clean_quote_and_ignores_ai_suggestions() -> None:
    essay = "Plastic bags is cheap. Plastic bags are cheap. Reusable bags help rivers."
    issues = [
        _lt_issue(essay, "is", category="GRAMMAR", errant_type="R:VERB:SVA"),
        _lt_issue(essay, "help", category="GRAMMAR", errant_type="R:VERB", source="llm"),
    ]
    fb = verify(
        essay,
        out(
            gra=criterion(
                point("Plastic bags is cheap", "Plastic bags are cheap", kind="strength"),
                point("Reusable bags help rivers", kind="strength"),
            )
        ),
        issues=issues,
    )
    assert [p.quotes for p in fb.criteria["gra"]] == [
        ("Plastic bags are cheap",),
        ("Reusable bags help rivers",),
    ]
    assert fb.flawed_strengths == 0
