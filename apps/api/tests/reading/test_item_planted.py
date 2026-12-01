import asyncio
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.reading import blind, item_planted
from app.reading.item_planted import (
    DRAFT,
    CaseSet,
    Checkpoint,
    Result,
    Review,
    load_cases,
    load_public_passages,
    run_batch,
)
from app.reading.items import check
from app.texts.bank import DEFAULT_DIR


@pytest.fixture(scope="module")
def draft() -> CaseSet:
    return load_cases(DRAFT)


@pytest.fixture(scope="module")
def passages() -> dict[str, str]:
    return load_public_passages(DEFAULT_DIR)


def review_of(draft: CaseSet) -> Review:
    return Review(case_set_sha256=draft.digest(), expert_reviewer="scripted-test-review")


def test_draft_bank_passages_and_constructed_absences(
    draft: CaseSet, passages: dict[str, str]
) -> None:
    draft.validate_passages(passages)
    assert Counter(case.fault for case in draft.cases) == {
        None: 50,
        "wrong_key": 20,
        "answer_absent": 15,
        "two_defensible_answers": 15,
    }
    for case in draft.cases:
        problems = check(case.item, passages[case.item.text])
        if case.fault is None:
            assert problems == []
        if case.fault == "answer_absent":
            assert len(problems) == 1 and problems[0].endswith("is not in the passage")


def test_resume_only_retries_unanswered_cases(
    draft: CaseSet, passages: dict[str, str], tmp_path: Path
) -> None:
    path = tmp_path / "report.json"
    review = review_of(draft)
    checkpoint = Checkpoint.open(path, draft, review)
    first, second = draft.cases[:2]
    prompts = iter([None, blind.Reply(answer="TRUE"), blind.Reply(answer="TRUE")])
    seen: list[str] = []

    async def ask(_system: str, prompt: str) -> blind.Reply | None:
        seen.append(prompt)
        return next(prompts)

    def run(current: Checkpoint, limit: int) -> tuple[int, int]:
        return asyncio.run(
            run_batch(
                draft,
                passages,
                current,
                ask,
                lambda: "scripted",
                lambda: current.save(draft, path),
                limit=limit,
            )
        )

    assert run(checkpoint, 2) == (2, 1)
    assert set(checkpoint.results) == {second.item.id}
    resumed = Checkpoint.open(path, draft, review)
    assert run(resumed, 1) == (1, 1)
    assert set(resumed.results) == {first.item.id, second.item.id}
    assert seen[0] == seen[2]
    assert resumed.report(draft)["meets_bar"] is None

    with pytest.raises(ValueError, match="different case set or expert review"):
        Checkpoint.open(path, draft, review.model_copy(update={"expert_reviewer": "someone else"}))
    with pytest.raises(ValueError, match="missing or changed bank passage"):
        draft.validate_passages({**passages, first.item.text: "A changed passage."})


def test_gate_boundaries_and_missed_ambiguity(draft: CaseSet, tmp_path: Path) -> None:
    checkpoint = Checkpoint.open(tmp_path / "report.json", draft, review_of(draft))
    flagged = Result(outcome="needs_review", answer="answer", model="scripted")
    passed = Result(outcome="verified", answer="answer", model="scripted")
    faults = [case for case in draft.cases if case.fault is not None]
    controls = [case for case in draft.cases if case.fault is None]
    missed = [case for case in faults if case.fault == "two_defensible_answers"][:5]
    for case in faults:
        checkpoint.results[case.item.id] = passed if case in missed else flagged
    for index, case in enumerate(controls):
        checkpoint.results[case.item.id] = flagged if index < 5 else passed

    report = checkpoint.report(draft)
    assert report["meets_bar"] is True
    assert report["caught_k"] == 45
    assert report["false_alarms_k"] == 5
    assert "95%" in str(report["caught"])
    assert "95%" in str(report["false_alarms"])
    checkpoint.results[controls[5].item.id] = flagged
    assert checkpoint.report(draft)["meets_bar"] is False
    checkpoint.results[controls[5].item.id] = passed
    next_caught = next(case for case in faults if case not in missed)
    checkpoint.results[next_caught.item.id] = passed
    assert checkpoint.report(draft)["meets_bar"] is False


def test_cli_checkpoints_with_database(
    draft: CaseSet, database_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = SimpleNamespace(
        database_url=database_url,
        reading_texts_dir=DEFAULT_DIR,
        llm_price_input_per_mtok=0,
        llm_price_output_per_mtok=0,
        export_worker_environment=lambda: None,
    )
    monkeypatch.setattr("app.config.get_settings", lambda: settings)

    async def ask(_system: str, _prompt: str) -> blind.Reply:
        return blind.Reply(answer="TRUE")

    monkeypatch.setattr(item_planted, "gateway_ask", lambda _observe: (ask, lambda: "scripted"))
    report = tmp_path / "report.json"
    review = review_of(draft)
    review_path = tmp_path / "review.json"
    review_path.write_text(review.model_dump_json(), "utf-8")
    args = ["run", "--review", str(review_path), "--report", str(report), "--max-checks", "1"]
    assert item_planted.main(args) == 0
    assert item_planted.main(args) == 0
    checkpoint = Checkpoint.open(report, draft, review)
    assert set(checkpoint.results) == {case.item.id for case in draft.cases[:2]}
    assert checkpoint.report(draft)["meets_bar"] is None
