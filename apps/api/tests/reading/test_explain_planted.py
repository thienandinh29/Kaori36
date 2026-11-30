"""Step 4.3f part 2: the planted test of the explanation checker (faults made by code, scoring)."""

import asyncio
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from app.reading import explain as ex
from app.reading import explain_planted as pl
from app.reading.explain import CheckReply, ClaimMark, TrapPick
from app.reading.items import Mcq, _norm
from app.writing.analysis import paragraphs
from tests.reading.test_explain import good_mcq, items
from tests.reading.test_generation import PASSAGE

WHY = "Bài nói rõ điều này nên đáp án đúng, bạn hãy đọc câu được trích."


def sources(n_texts: int = 3) -> list[pl.Source]:
    """Questions from `n_texts` copies of the bees passage under different slugs."""
    out = []
    base = items()
    for t in range(n_texts):
        slug = f"bees{t}"
        for item_id, item in base.items():
            if item_id.endswith("headings-1"):
                continue
            if isinstance(item, Mcq):
                explanation = ex.check(good_mcq(), item, PASSAGE).explanation
            else:
                quote = (
                    item.evidence[0]
                    if item.evidence
                    else "Worker bees collect nectar from flowers."
                )
                explanation = {
                    "key": {"why_vi": WHY + f" ({item_id})", "quotes": [quote]},
                    "wrong": [],
                }
            assert explanation is not None
            copy = item.model_copy(update={"id": f"{slug}-{item_id}", "text": slug})
            out.append(pl.Source(copy.id, slug, copy, PASSAGE, explanation))
    return out


def test_other_text_takes_a_claim_text_from_another_passage() -> None:
    src = sources()
    import random

    case = pl._other_text(src[0], src, random.Random(3))
    assert case is not None and case.fault == "other_text" and case.claim is not None
    donor_slug = case.note.split(" comes from ")[1].split("-")[0]
    assert donor_slug != src[0].text_slug
    texts = [c for c in ex.claims(case.explanation)]
    assert texts != ex.claims(src[0].explanation)


def test_other_paragraph_quotes_a_real_sentence_of_another_paragraph() -> None:
    import random

    src = next(s for s in sources(1) if s.explanation["key"]["quotes"] and s.item.evidence)
    case = pl._other_paragraph(src, random.Random(1))
    assert case is not None and case.claim == 1
    quote = case.explanation["key"]["quotes"][0]
    assert _norm(quote) in _norm(PASSAGE)  # still a real sentence: code checks would not catch it
    original = pl._paragraph_of(PASSAGE, src.explanation["key"]["quotes"][0])
    assert pl._paragraph_of(PASSAGE, quote) != original
    assert len(paragraphs(PASSAGE)) == 3


def test_wrong_trap_swaps_for_a_contradicting_trap_and_key_for_wrong_is_multiple_choice_only() -> (
    None
):
    import random

    mcq = next(s for s in sources(1) if isinstance(s.item, Mcq))
    case = pl._wrong_trap(mcq, random.Random(2))
    assert case is not None and case.claim is not None and case.claim >= 2
    before = mcq.explanation["wrong"][case.claim - 2]["trap"]
    assert case.explanation["wrong"][case.claim - 2]["trap"] == pl.TRAP_SWAP[before]
    key = pl._key_for_wrong(mcq, random.Random(2))
    assert key is not None and key.claim == 1
    named = [w["option"] for w in mcq.explanation["wrong"]]
    assert any(f"«{o}»" in key.explanation["key"]["why_vi"] for o in named)
    tfng = next(s for s in sources(1) if not isinstance(s.item, Mcq))
    assert pl._key_for_wrong(tfng, random.Random(2)) is None
    assert pl._wrong_trap(tfng, random.Random(2)) is None
    assert mcq.explanation == ex.check(good_mcq(), mcq.item, PASSAGE).explanation  # not changed


def test_plant_makes_distinct_cases_deterministically_and_spreads_the_kinds() -> None:
    src = sources(4)  # 16 questions
    cases = pl.plant(src, seed=7, faulty=8, good=6)
    assert len(cases) == 14 and [c.id for c in cases] == [f"p{n:02d}" for n in range(1, 15)]
    assert len({c.item_id for c in cases}) == 14  # each question once
    planted = [c for c in cases if c.fault]
    assert len(planted) == 8 and all(c.claim for c in planted)
    kinds = {c.fault for c in planted}
    assert len(kinds) >= 3  # spread over the kinds the questions allow
    again = pl.plant(src, seed=7, faulty=8, good=6)
    assert [(c.item_id, c.fault, c.claim) for c in again] == [
        (c.item_id, c.fault, c.claim) for c in cases
    ]
    assert all(c.result is None and c.item["id"] == c.item_id for c in cases)
    with pytest.raises(ValueError, match="need"):
        pl.plant(src, seed=7, faulty=10, good=10)


def marks(case: pl.Case, unsupported: set[int], picks: dict[int, str] | None = None) -> CheckReply:
    """A reply marking every claim; by default the checker picks the trap the explanation names."""
    n = len(ex.claims(case.explanation))
    named = {i: case.explanation["wrong"][i - 2]["trap"] for i in range(2, n + 1)}
    chosen = named if picks is None else picks
    return CheckReply(
        claims=[ClaimMark(n=i, supported=i not in unsupported) for i in range(1, n + 1)],
        traps=[TrapPick(n=i, trap=t) for i, t in chosen.items()],
    )


def test_a_fault_is_caught_only_when_its_own_claim_is_marked_not_supported() -> None:
    cases = pl.plant(sources(4), seed=7, faulty=8, good=6)
    planted = next(c for c in cases if c.fault and len(ex.claims(c.explanation)) > 1)
    assert planted.claim is not None
    other = next(n for n in range(1, len(ex.claims(planted.explanation)) + 1) if n != planted.claim)
    assert pl.judge(planted, marks(planted, {planted.claim}))["caught"] is True  # type: ignore[index]
    assert pl.judge(planted, marks(planted, {other}))["caught"] is False  # type: ignore[index]
    mcq = next(s for s in sources(1) if isinstance(s.item, Mcq))
    good = pl.Case("g", mcq.item_id, mcq.text_slug, "d", {}, mcq.explanation)  # an unplanted MCQ
    kept = {"traps_removed": [], "traps_kept": 3, "traps_total": 3}
    assert pl.judge(good, marks(good, set())) == {"unsupported": [], "alarm": False, **kept}
    assert pl.judge(good, marks(good, {1})) == {"unsupported": [1], "alarm": True, **kept}
    assert pl.judge(good, CheckReply(claims=[])) is None  # every claim must be marked
    no_picks = marks(good, set(), picks={})
    assert pl.judge(good, no_picks) is None  # every wrong option needs a trap pick
    swapped = {2: "opposite", 3: "not_stated", 4: "outside_knowledge"}
    differs = pl.judge(good, marks(good, set(), picks=swapped))
    assert differs is not None and differs["alarm"] is False  # a different pick is no alarm
    assert differs["traps_removed"] == [2] and differs["traps_kept"] == 2
    assert pl.judge(good, None) is None


def test_a_swapped_trap_is_caught_when_the_blind_pick_differs_from_it() -> None:
    import random

    mcq = next(s for s in sources(1) if isinstance(s.item, Mcq))
    case = pl._wrong_trap(mcq, random.Random(2))
    assert case is not None and case.claim is not None
    real = mcq.explanation["wrong"][case.claim - 2]["trap"]  # what the checker would pick blind
    picks = {i: w["trap"] for i, w in enumerate(mcq.explanation["wrong"], 2)}
    result = pl.judge(case, marks(case, set(), picks=picks))
    assert result is not None and result["caught"] is True and result["unsupported"] == []
    assert result["traps_removed"] == [case.claim] and picks[case.claim] == real
    agrees = {**picks, case.claim: case.explanation["wrong"][case.claim - 2]["trap"]}
    result = pl.judge(case, marks(case, set(), picks=agrees))
    assert result is not None and result["caught"] is False  # the swap would go unseen


def synthetic(caught: int, alarms: int, removed: int = 0) -> list[pl.Case]:
    out = []
    for i in range(20):
        out.append(
            pl.Case(
                f"f{i}",
                f"i{i}",
                "t",
                "d",
                {},
                {"key": {}, "wrong": []},
                "other_text",
                1,
                result={
                    "unsupported": [1] if i < caught else [],
                    "caught": i < caught,
                    "traps_removed": [],
                },
            )
        )
    for i in range(20):
        out.append(
            pl.Case(
                f"g{i}",
                f"j{i}",
                "t",
                "d",
                {},
                {"key": {}, "wrong": []},
                result={
                    "unsupported": [1] if i < alarms else [],
                    "alarm": i < alarms,
                    "traps_removed": [2, 3, 4] if i < removed else [],
                    "traps_kept": 0 if i < removed else 3,
                    "traps_total": 3,
                },
            )
        )
    return out


def test_the_report_has_exact_intervals_and_says_the_bar_only_when_complete() -> None:
    passing = pl.report(synthetic(19, 1), "ernie", date(2026, 11, 29))
    assert passing["meets_bar"] is True and passing["caught"].startswith("19/20 = 95%")
    assert "\\" not in passing["set"] and "/" in passing["set"]
    assert "95%:" in passing["false_alarms"] and passing["alarms_k"] == 1
    assert (
        pl.report(synthetic(17, 0), "e", date(2026, 11, 29))["meets_bar"] is False
    )  # too few caught
    assert (
        pl.report(synthetic(20, 3), "e", date(2026, 11, 29))["meets_bar"] is False
    )  # too many alarms
    # the trap keep rate is the third bar: exactly half kept passes, less does not
    assert pl.report(synthetic(20, 0, removed=10), "e", date(2026, 11, 29))["meets_bar"] is True
    fewer = pl.report(synthetic(20, 0, removed=11), "e", date(2026, 11, 29))
    assert fewer["meets_bar"] is False and fewer["trap_keep_k"] == 27 and fewer["trap_total"] == 60
    half = synthetic(20, 0)
    half[0].result = None
    out = pl.report(half, "e", date(2026, 11, 29))
    assert out["meets_bar"] is None and out["answered"] == 39  # not complete: no verdict
    assert (
        out["misses"] == []
        and pl.report(synthetic(18, 2), "e", date(2026, 11, 29))["meets_bar"] is True
    )
    assert len(pl.report(synthetic(18, 2), "e", date(2026, 11, 29))["misses"]) == 2


def test_runs_resume_skip_stale_passages_and_respect_the_daily_limit(tmp_path: Path) -> None:
    cases = pl.plant(sources(4), seed=7, faulty=8, good=6)
    asked: list[str] = []

    async def ask(system: str, text: str) -> CheckReply | None:
        asked.append(text)
        # the first reply is unusable; then every claim is marked (extra numbers are ignored)
        everything = [ClaimMark(n=i, supported=True) for i in range(1, 13)]
        picks = [TrapPick(n=i, trap="word_match") for i in range(2, 13)]
        return None if len(asked) == 1 else CheckReply(claims=everything, traps=picks)

    passages = {f"bees{t}": PASSAGE for t in range(4)}
    first = asyncio.run(pl.run_cases(cases, passages, ask, limit=5))
    assert first == {"asked": 5, "usable": 4, "unusable": 1, "stale": 0}
    report_path = tmp_path / "report.json"
    set_path = tmp_path / "set.yaml"
    pl.save_set(cases, set_path)
    pl.write_report(cases, "ernie", report_path, date(2026, 11, 29))
    again = pl.load_set(set_path)
    assert [c.id for c in again] == [c.id for c in cases] and all(c.result is None for c in again)
    pl.load_results(again, report_path)
    assert sum(1 for c in again if c.result is not None) == 4  # the run goes on where it stopped
    stale = {**passages, "bees0": PASSAGE + " Edited."}
    rest = asyncio.run(pl.run_cases(again, stale, lambda s, t: ask(s, t), limit=100))
    assert rest["stale"] == sum(1 for c in again if c.text_slug == "bees0" and c.result is None)
    assert rest["asked"] + 4 + rest["stale"] == len(again)
    final = pl.report(again, "ernie", date(2026, 11, 29))
    assert final["caught_k"] == sum(1 for c in again if c.fault and c.result and c.result["caught"])


def test_the_set_records_what_was_planted_and_the_explanation_as_the_checker_sees_it(
    tmp_path: Path,
) -> None:
    cases = pl.plant(sources(4), seed=7, faulty=8, good=6)
    path = tmp_path / "set.yaml"
    pl.save_set(cases, path)
    text = path.read_text("utf-8")
    assert "fault: other_text" in text or "fault: wrong_trap" in text
    loaded: list[Any] = pl.load_set(path)
    assert [c.explanation for c in loaded] == [c.explanation for c in cases]
    assert [c.note for c in loaded] == [c.note for c in cases]
