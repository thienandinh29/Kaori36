"""Run CP2b against the production blind Reading question checker."""

import argparse
import asyncio
import json
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, Self

import psycopg
import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.evalkit.stats import rate
from app.reading import blind
from app.reading.calls import CallLog
from app.reading.items import Item
from app.reading.pipeline import gateway_ask
from app.reading.pipeline import sha256 as passage_digest
from app.sources.candidates import load_candidates
from app.texts.bank import DEFAULT_CANDIDATES, DEFAULT_DIR, REPO, load_bank
from app.writing.model_calls import Prices

Fault = Literal["wrong_key", "answer_absent", "two_defensible_answers"]
FAULTS: tuple[Fault, ...] = ("wrong_key", "answer_absent", "two_defensible_answers")
BAR_CAUGHT = 45
BAR_ALARMS = 5
GROUP_SIZE = 50
DRAFT = REPO / "evals" / "verifier" / "planted-reading-items-draft.yaml"


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passage_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    item: Item
    fault: Fault | None = None
    note: str = ""


class CaseSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cases: list[Case]

    @model_validator(mode="after")
    def validate_design(self) -> Self:
        counts = Counter(case.fault for case in self.cases)
        if len(self.cases) != 2 * GROUP_SIZE or counts[None] != GROUP_SIZE:
            raise ValueError("CP2b requires 50 controls and 50 faults")
        if any(counts[fault] == 0 for fault in FAULTS):
            raise ValueError("CP2b requires all three fault types")
        if len({case.item.id for case in self.cases}) != len(self.cases):
            raise ValueError("each case must use a distinct bank question")
        if any(case.fault and not case.note.strip() for case in self.cases):
            raise ValueError("each planted fault needs a review note")
        return self

    def digest(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()

    def validate_passages(self, passages: Mapping[str, str]) -> None:
        digests = {slug: passage_digest(text) for slug, text in passages.items()}
        for case in self.cases:
            if digests.get(case.item.text) != case.passage_sha256:
                raise ValueError(f"missing or changed bank passage for {case.item.id}")


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_set_sha256: str
    expert_reviewer: str = Field(min_length=1)


class Result(BaseModel):
    outcome: blind.Outcome
    answer: str
    model: str = Field(min_length=1)


class Checkpoint(BaseModel):
    case_set_sha256: str
    expert_reviewer: str
    results: dict[str, Result] = Field(default_factory=dict)

    @classmethod
    def open(cls, path: Path, cases: CaseSet, review: Review) -> Self:
        digest = cases.digest()
        if review.case_set_sha256 != digest or not review.expert_reviewer.strip():
            raise ValueError("the expert review must identify this exact case set")
        if not path.exists():
            return cls(case_set_sha256=digest, expert_reviewer=review.expert_reviewer)
        saved = cls.model_validate_json(path.read_text("utf-8"))
        if saved.case_set_sha256 != digest or saved.expert_reviewer != review.expert_reviewer:
            raise ValueError("the existing report belongs to a different case set or expert review")
        if set(saved.results).difference(case.item.id for case in cases.cases):
            raise ValueError("the existing report contains a result for an unknown case")
        return saved

    def report(self, cases: CaseSet) -> dict[str, object]:
        caught = Counter[str]()
        answered = Counter[str]()
        totals = Counter(case.fault or "control" for case in cases.cases)
        for case in cases.cases:
            result = self.results.get(case.item.id)
            if result is None:
                continue
            group = case.fault or "control"
            answered[group] += 1
            caught[group] += int(result.outcome == "needs_review")
        faults_caught = sum(caught[fault] for fault in FAULTS)
        faults_answered = sum(answered[fault] for fault in FAULTS)
        alarms = caught["control"]
        complete = len(self.results) == len(cases.cases)
        return {
            **self.model_dump(mode="json"),
            "basis": "Expert review and faults by construction",
            "updated_at": datetime.now(UTC).isoformat(),
            "answered": len(self.results),
            "cases": len(cases.cases),
            "models": dict(Counter(result.model for result in self.results.values())),
            "caught": str(rate(faults_caught, faults_answered)),
            "false_alarms": str(rate(alarms, answered["control"])),
            "caught_k": faults_caught,
            "false_alarms_k": alarms,
            "by_fault": {
                fault: {
                    "cases": totals[fault],
                    "answered": answered[fault],
                    "caught": caught[fault],
                }
                for fault in FAULTS
            },
            "meets_bar": (
                faults_caught >= BAR_CAUGHT and alarms <= BAR_ALARMS if complete else None
            ),
        }

    def save(self, cases: CaseSet, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.report(cases), ensure_ascii=False, indent=2) + "\n"
        with TemporaryDirectory(dir=path.parent) as directory:
            temporary = Path(directory) / path.name
            temporary.write_text(payload, "utf-8")
            temporary.replace(path)


async def run_batch(
    cases: CaseSet,
    passages: Mapping[str, str],
    checkpoint: Checkpoint,
    ask: blind.Ask,
    model: Callable[[], str | None],
    save: Callable[[], None],
    *,
    limit: int,
    delay: float = 0,
) -> tuple[int, int]:
    """Return attempted and usable counts for this batch."""
    cases.validate_passages(passages)
    attempted = usable = 0
    for case in cases.cases:
        if attempted >= limit:
            break
        if case.item.id in checkpoint.results:
            continue
        if attempted and delay:
            await asyncio.sleep(delay)
        outcome, answer = await blind.check(case.item, passages[case.item.text], ask)
        attempted += 1
        if answer is None:
            continue
        model_name = model()
        if model_name is None:
            raise ValueError("usable checker reply without its model id")
        checkpoint.results[case.item.id] = Result(outcome=outcome, answer=answer, model=model_name)
        save()
        usable += 1
    return attempted, usable


def load_cases(path: Path) -> CaseSet:
    return CaseSet.model_validate(yaml.safe_load(path.read_text("utf-8")))


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - database and models
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inspect", "run"))
    parser.add_argument("--set", type=Path, default=DRAFT)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--max-checks", type=int, default=40)
    parser.add_argument("--delay", type=float, default=5)
    args = parser.parse_args(argv)

    cases = load_cases(args.set)
    if args.command == "inspect":
        passages = load_public_passages(DEFAULT_DIR)
        cases.validate_passages(passages)
        print(
            json.dumps(
                {
                    "case_set_sha256": cases.digest(),
                    "cases": dict(Counter(case.fault or "control" for case in cases.cases)),
                },
                indent=2,
            )
        )
        return 0

    if args.review is None or args.report is None:
        parser.error("run needs --review and --report")
    if args.max_checks < 1 or args.delay < 0:
        parser.error("--max-checks must be positive and --delay must be non-negative")
    if args.report.resolve() in {args.set.resolve(), args.review.resolve()}:
        parser.error("--report must be a separate file")
    review = Review.model_validate_json(args.review.read_text("utf-8"))
    checkpoint = Checkpoint.open(args.report, cases, review)
    if len(checkpoint.results) == len(cases.cases):
        print("The existing report is complete.")
        return 0

    from app.config import get_settings
    from app.llm.providers import default_gateway

    settings = get_settings()
    settings.export_worker_environment()
    routes = default_gateway().routing.tiers.get("free", {}).get("reading_check", [])
    if not routes or any(not route.model.endswith(":free") for route in routes):
        parser.error("CP2b needs a free-only reading_check route")
    passages = load_public_passages(settings.reading_texts_dir)
    log = CallLog(Prices(settings.llm_price_input_per_mtok, settings.llm_price_output_per_mtok))
    ask, model = gateway_ask(log.observe)
    with psycopg.connect(settings.database_url) as conn:
        row = conn.execute(
            "select pg_try_advisory_lock(hashtextextended(%s, 0))",
            (str(args.report.resolve()),),
        ).fetchone()
        if row is None or not row[0]:
            parser.error("another CP2b run is writing this report")
        checkpoint = Checkpoint.open(args.report, cases, review)
        try:
            attempted, usable = asyncio.run(
                run_batch(
                    cases,
                    passages,
                    checkpoint,
                    ask,
                    model,
                    lambda: checkpoint.save(cases, args.report),
                    limit=args.max_checks,
                    delay=args.delay,
                )
            )
        finally:
            log.flush(conn, datetime.now(UTC))
            conn.commit()
    print(
        f"Attempted {attempted}, {usable} usable. "
        f"{len(checkpoint.results)}/{len(cases.cases)} saved."
    )
    print(log.summary())
    return 0


def load_public_passages(folder: Path) -> dict[str, str]:
    bank = load_bank(folder, load_candidates(DEFAULT_CANDIDATES))
    return {text.entry.slug: text.text for text in bank.texts}


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
