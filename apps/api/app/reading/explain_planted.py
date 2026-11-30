"""The planted test of the explanation checker (step 4.3f part 2: the gate before learner pages).

Spec: specs/listening-reading/step-4.3f.md ("Part 2: the planted test").

    uv run python -m app.reading.explain_planted build [--seed 1] [--faulty 20] [--good 20]
    uv run python -m app.reading.explain_planted run [--max-checks 40]

`build` takes real explanations that passed the code checks and that the checker has not read,
leaves some as written and plants one fault by code in one known claim of the others, so the truth
is known by construction. `run` asks the checker about each case (resumable: the free checker
allows about 50 requests a day) and writes the report: faults caught (only when the planted claim
itself is marked not supported) and false alarms on the unplanted cases, with exact 95% intervals,
and whether the bar (at least 18/20 caught, at most 2/20 alarms) is met.
"""

import argparse
import asyncio
import copy
import json
import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]
from pydantic import TypeAdapter

from app.config import REPO_ROOT
from app.evalkit.stats import rate
from app.reading.explain import (
    CHECK_SYSTEM,
    Ask,
    CheckReply,
    ReadingItem,
    _digest,
    check_prompt,
    claims,
    trap_picks,
)
from app.reading.items import Item, Mcq, _norm
from app.writing.analysis import paragraphs

_ITEM: TypeAdapter[ReadingItem] = TypeAdapter(Item)
SET = REPO_ROOT / "evals" / "verifier" / "planted-reading-explanations.yaml"
REPORT = REPO_ROOT / "evals" / "baselines" / "reading-explain-planted.json"
FAULTS = ("other_text", "other_paragraph", "wrong_trap", "key_for_wrong")
# A trap swapped for one that contradicts it: "the passage says the opposite" against "the passage
# does not say"; "true in real life but not in the passage" and "partly true" to one of those.
TRAP_SWAP = {
    "opposite": "not_stated",
    "not_stated": "opposite",
    "outside_knowledge": "opposite",
    "partly_true": "not_stated",
}
BAR_CAUGHT, BAR_ALARMS = 18, 2
BAR_TRAP_KEEP = 0.5  # an assumption: fewer kept trap names are too rare to be worth showing
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class Source:
    item_id: str
    text_slug: str
    item: ReadingItem
    passage: str
    explanation: dict[str, Any]


@dataclass
class Case:
    id: str
    item_id: str
    text_slug: str
    passage_sha256: str
    item: dict[str, Any]
    explanation: dict[str, Any]
    fault: str | None = None  # None: nothing planted
    claim: int | None = None  # the planted claim's number (1 = the key's)
    note: str = ""
    result: dict[str, Any] | None = field(default=None)  # filled by `run`


# --- Planting ---


def _sentences(passage: str) -> list[tuple[int, str]]:
    """(paragraph number, sentence) for every sentence of at least six words."""
    out: list[tuple[int, str]] = []
    for p, text in enumerate(paragraphs(passage)):
        for s in _SENTENCE.split(text.strip()):
            if len(s.split()) >= 6:
                out.append((p, s.strip()))
    return out


def _paragraph_of(passage: str, quote: str) -> int | None:
    q = _norm(quote)
    for p, text in enumerate(paragraphs(passage)):
        if q in _norm(text):
            return p
    return None


def _other_text(src: Source, donors: Sequence[Source], rng: random.Random) -> Case | None:
    others = [d for d in donors if d.text_slug != src.text_slug]
    if not others:
        return None
    donor = rng.choice(others)
    e = copy.deepcopy(src.explanation)
    target = rng.choice(range(1, 2 + len(e["wrong"])))
    text = donor.explanation["key"]["why_vi"]
    if target == 1:
        e["key"]["why_vi"] = text
    else:
        e["wrong"][target - 2]["why_vi"] = text
    return Case(
        "",
        src.item_id,
        src.text_slug,
        _digest(src.passage),
        {},
        e,
        "other_text",
        target,
        f"claim {target}'s text comes from {donor.item_id} (another passage)",
    )


def _other_paragraph(src: Source, rng: random.Random) -> Case | None:
    quotes = src.explanation["key"]["quotes"]
    here = {_paragraph_of(src.passage, q) for q in quotes}
    if None in here:
        return None
    elsewhere = [s for p, s in _sentences(src.passage) if p not in here]
    if not elsewhere:
        return None
    e = copy.deepcopy(src.explanation)
    e["key"]["quotes"] = [rng.choice(elsewhere)]
    return Case(
        "",
        src.item_id,
        src.text_slug,
        _digest(src.passage),
        {},
        e,
        "other_paragraph",
        1,
        "the key's quote is a sentence from another paragraph",
    )


def _wrong_trap(src: Source, rng: random.Random) -> Case | None:
    options = [i for i, w in enumerate(src.explanation["wrong"]) if w["trap"] in TRAP_SWAP]
    if not options:
        return None
    i = rng.choice(options)
    e = copy.deepcopy(src.explanation)
    before = e["wrong"][i]["trap"]
    e["wrong"][i]["trap"] = TRAP_SWAP[before]
    return Case(
        "",
        src.item_id,
        src.text_slug,
        _digest(src.passage),
        {},
        e,
        "wrong_trap",
        i + 2,
        f"claim {i + 2}'s trap {before} was swapped for {TRAP_SWAP[before]}",
    )


def _key_for_wrong(src: Source, rng: random.Random) -> Case | None:
    if not isinstance(src.item, Mcq) or not src.explanation["wrong"]:
        return None
    w = rng.choice(src.explanation["wrong"])
    e = copy.deepcopy(src.explanation)
    e["key"]["why_vi"] = (
        f"Đáp án đúng là «{w['option']}», vì bài đọc nói đúng như vậy, bạn hãy đọc câu được trích."
    )
    e["key"]["quotes"] = list(w["quotes"]) or list(src.explanation["key"]["quotes"])
    return Case(
        "",
        src.item_id,
        src.text_slug,
        _digest(src.passage),
        {},
        e,
        "key_for_wrong",
        1,
        f"the key's claim names a wrong option ({w['option']!r}) as the answer",
    )


def _make(kind: str, src: Source, pool: Sequence[Source], rng: random.Random) -> Case | None:
    if kind == "other_text":
        return _other_text(src, pool, rng)
    if kind == "other_paragraph":
        return _other_paragraph(src, rng)
    if kind == "wrong_trap":
        return _wrong_trap(src, rng)
    return _key_for_wrong(src, rng)


# The kinds that only some questions allow come first, so they get their share.
_SCARCE_FIRST = ("key_for_wrong", "wrong_trap", "other_paragraph", "other_text")


def plant(sources: Sequence[Source], seed: int, faulty: int = 20, good: int = 20) -> list[Case]:
    """`good` unplanted cases and `faulty` cases with one fault each, from distinct questions.

    Each kind gets an even share of `faulty` where the questions allow it (the scarcer kinds are
    filled first); any shortfall is made up with the kinds that apply. Raises ValueError when there
    are not enough questions.
    """
    rng = random.Random(seed)
    pool = list(sources)
    rng.shuffle(pool)
    if len(pool) < faulty + good:
        raise ValueError(f"need {faulty + good} explanations, have {len(pool)}")
    share = {
        k: faulty // len(FAULTS) + (1 if i < faulty % len(FAULTS) else 0)
        for i, k in enumerate(_SCARCE_FIRST)
    }
    made: dict[str, Case] = {}
    counts = dict.fromkeys(FAULTS, 0)
    for kind in _SCARCE_FIRST:
        for src in pool:
            if counts[kind] >= share[kind]:
                break
            if src.item_id in made:
                continue
            case = _make(kind, src, pool, rng)
            if case is not None:
                case.item = src.item.model_dump(mode="json")
                made[src.item_id] = case
                counts[kind] += 1
    for src in pool:  # a shortfall: any kind that applies, the least used first
        if len(made) >= faulty:
            break
        if src.item_id in made:
            continue
        for kind in sorted(FAULTS, key=lambda k: counts[k]):
            case = _make(kind, src, pool, rng)
            if case is not None:
                case.item = src.item.model_dump(mode="json")
                made[src.item_id] = case
                counts[kind] += 1
                break
    if len(made) < faulty:
        raise ValueError("not enough questions a fault can be planted in")
    unplanted = [s for s in pool if s.item_id not in made][:good]
    if len(unplanted) < good:
        raise ValueError(f"need {good} unplanted explanations, have {len(unplanted)}")
    cases = list(made.values())
    for src in unplanted:
        cases.append(
            Case(
                "",
                src.item_id,
                src.text_slug,
                _digest(src.passage),
                src.item.model_dump(mode="json"),
                copy.deepcopy(src.explanation),
            )
        )
    rng.shuffle(cases)  # the checker sees them in no telling order
    for n, c in enumerate(cases, start=1):
        c.id = f"p{n:02d}"
    return cases


# --- Scoring ---


def judge(case: Case, reply: CheckReply | None) -> dict[str, Any] | None:
    """The case's result from the checker's reply; None when it did not mark every claim or did not
    pick a trap for every wrong option (an unusable reply is asked again).

    A planted fault is caught when its claim is marked not supported or, for a swapped trap, when
    the checker's blind pick differs from the swapped trap (the name would be removed). On an
    unplanted case, a claim marked not supported is an alarm (the explanation would be hidden); a
    trap the checker's pick differs from only removes the name, so it is counted apart.
    """
    if reply is None:
        return None
    total = len(claims(case.explanation))
    marks = {c.n: c.supported for c in reply.claims if 1 <= c.n <= total}
    picks = trap_picks(reply, total)
    if set(marks) != set(range(1, total + 1)) or set(picks) != set(range(2, total + 1)):
        return None
    unsupported = sorted(n for n, ok in marks.items() if not ok)
    removed = sorted(n for n in picks if picks[n] != case.explanation["wrong"][n - 2]["trap"])
    if case.fault is None:
        return {
            "unsupported": unsupported,
            "alarm": bool(unsupported),
            "traps_removed": removed,
            "traps_kept": (total - 1) - len(removed),
            "traps_total": total - 1,
        }
    caught = case.claim in unsupported or (case.fault == "wrong_trap" and case.claim in removed)
    return {"unsupported": unsupported, "traps_removed": removed, "caught": caught}


def report(
    cases: Sequence[Case], model: str | None, today: date, set_path: Path = SET
) -> dict[str, Any]:
    planted = [c for c in cases if c.fault]
    good = [c for c in cases if not c.fault]
    p_done = [c for c in planted if c.result is not None]
    g_done = [c for c in good if c.result is not None]
    caught = sum(1 for c in p_done if c.result and c.result["caught"])
    alarms = sum(1 for c in g_done if c.result and c.result["alarm"])
    kept = sum(c.result.get("traps_kept", 0) for c in g_done if c.result)
    total_traps = sum(c.result.get("traps_total", 0) for c in g_done if c.result)
    by_kind = {}
    for kind in FAULTS:
        done = [c for c in p_done if c.fault == kind]
        by_kind[kind] = {
            "planted": sum(1 for c in planted if c.fault == kind),
            "answered": len(done),
            "caught": sum(1 for c in done if c.result and c.result["caught"]),
        }
    complete = len(p_done) == len(planted) and len(g_done) == len(good)
    return {
        "set": set_path.resolve().relative_to(REPO_ROOT).as_posix(),
        "date": today.isoformat(),
        "model": model,
        "cases": len(cases),
        "answered": len(p_done) + len(g_done),
        "caught": str(rate(caught, len(p_done))),
        "false_alarms": str(rate(alarms, len(g_done))),
        "trap_keep": str(rate(kept, total_traps)),
        "trap_keep_k": kept,
        "trap_total": total_traps,
        "caught_k": caught,
        "planted": len(planted),
        "alarms_k": alarms,
        "good": len(good),
        "by_kind": by_kind,
        "misses": [
            {"case": c.id, "fault": c.fault, "note": c.note}
            for c in p_done
            if c.result and not c.result["caught"]
        ],
        "alarms": [
            {"case": c.id, "item": c.item_id, "unsupported": c.result["unsupported"]}
            for c in g_done
            if c.result and c.result["alarm"]
        ],
        "bar": (
            f"caught >= {BAR_CAUGHT}/20 and false alarms on support <= {BAR_ALARMS}/20 and at "
            f"least {BAR_TRAP_KEEP:.0%} of the unplanted traps kept"
        ),
        "meets_bar": None
        if not complete
        else (
            caught >= BAR_CAUGHT
            and alarms <= BAR_ALARMS
            and len(planted) == len(good) == 20
            and total_traps > 0
            and kept / total_traps >= BAR_TRAP_KEEP
        ),
        "note": (
            "Faults are planted by code, so the truth is known by construction; they are easier to "
            "spot than a model's own faults, so passing is necessary, not sufficient. An alarm on "
            "an "
            "unplanted case may be a real fault of the generator: the false-alarm rate is an upper "
            "bound. Intervals: exact 95%."
        ),
    }


# --- Files ---


def save_set(cases: Sequence[Case], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "about": "Planted test of the Reading explanation checker (step-4.3f.md, part 2).",
        "cases": [{k: v for k, v in vars(c).items() if k != "result"} for c in cases],
    }
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=110), "utf-8")


def load_set(path: Path) -> list[Case]:
    doc = yaml.safe_load(path.read_text("utf-8"))
    return [Case(**c) for c in doc["cases"]]


def load_results(cases: Sequence[Case], path: Path) -> None:
    """Results already in the report (a run continued on another day)."""
    if not path.exists():
        return
    done = json.loads(path.read_text("utf-8")).get("results", {})
    for c in cases:
        c.result = done.get(c.id)


def write_report(
    cases: Sequence[Case], model: str | None, path: Path, today: date, set_path: Path = SET
) -> dict[str, Any]:
    out = report(cases, model, today, set_path)
    out["results"] = {c.id: c.result for c in cases if c.result is not None}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", "utf-8")
    return out


async def run_cases(
    cases: Sequence[Case],
    passages: Mapping[str, str],
    ask: Ask,
    limit: int,
    *,
    delay: float = 0.0,
) -> dict[str, int]:
    """Ask about cases without a usable result, at most `limit`; a stale passage is skipped."""
    counts = {"asked": 0, "usable": 0, "unusable": 0, "stale": 0}
    for c in cases:
        if c.result is not None:
            continue
        if counts["asked"] >= limit:
            break
        passage = passages.get(c.text_slug)
        if passage is None or _digest(passage) != c.passage_sha256:
            counts["stale"] += 1
            continue
        if delay > 0 and counts["asked"] > 0:
            await asyncio.sleep(delay)
        item = _ITEM.validate_python(c.item)
        reply = await ask(CHECK_SYSTEM, check_prompt(item, passage, claims(c.explanation)))
        counts["asked"] += 1
        c.result = judge(c, reply)
        counts["usable" if c.result is not None else "unusable"] += 1
    return counts


def used_ids(paths: Sequence[Path]) -> set[str]:
    """Question ids already in other planted sets (a fresh set must not reuse them)."""
    out: set[str] = set()
    for path in paths:
        if path.exists():
            out |= {c.item_id for c in load_set(path)}
    return out


def sources(
    conn: Any,
    passages: Mapping[str, str],
    exclude: set[str] = frozenset(),  # type: ignore[assignment]
) -> list[Source]:  # pragma: no cover - database
    """Explanations that passed the code checks and that the checker has not read."""
    rows = conn.execute(
        "select e.item_id,i.text_slug,i.passage_sha256,i.item,e.explanation "
        "from reading_explanations e join reading_items i on i.id=e.item_id "
        "where e.status='generated' order by e.item_id"
    ).fetchall()
    out = []
    for item_id, slug, digest, data, explanation in rows:
        passage = passages.get(slug)
        if item_id not in exclude and passage is not None and _digest(passage) == digest:
            out.append(Source(item_id, slug, _ITEM.validate_python(data), passage, explanation))
    return out


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - database and models
    import psycopg

    from app.config import get_settings
    from app.reading.calls import CallLog
    from app.reading.explain import gateway_ask
    from app.services.reading_review import load_passages
    from app.writing.model_calls import Prices

    parser = argparse.ArgumentParser(prog="python -m app.reading.explain_planted")
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--seed", type=int, default=1)
    b.add_argument("--faulty", type=int, default=20)
    b.add_argument("--good", type=int, default=20)
    b.add_argument("--out", type=Path, default=SET)
    b.add_argument("--exclude", type=Path, nargs="*", default=[], help="sets already used")
    r = sub.add_parser("run")
    r.add_argument("--set", type=Path, default=SET)
    r.add_argument("--report", type=Path, default=REPORT)
    r.add_argument("--max-checks", type=int, default=40)
    r.add_argument("--delay", type=float, default=0.0, help="seconds to wait between cases")
    args = parser.parse_args(argv)
    settings = get_settings()
    settings.export_worker_environment()
    passages = load_passages(settings.reading_texts_dir)
    if args.cmd == "build":
        with psycopg.connect(settings.database_url) as conn:
            avoid = used_ids(args.exclude)
            cases = plant(sources(conn, passages, avoid), args.seed, args.faulty, args.good)
        save_set(cases, args.out)
        print(f"{len(cases)} cases written to {args.out}")
        return 0
    cases = load_set(args.set)
    load_results(cases, args.report)
    earlier = json.loads(args.report.read_text("utf-8")) if args.report.exists() else {}
    now = datetime.now(UTC)
    log = CallLog(Prices(settings.llm_price_input_per_mtok, settings.llm_price_output_per_mtok))
    ask, model = gateway_ask(log.observe)
    counts = asyncio.run(run_cases(cases, passages, ask, args.max_checks, delay=args.delay))
    with psycopg.connect(settings.database_url) as conn:
        log.flush(conn, now)
        conn.commit()
    out = write_report(cases, model() or earlier.get("model"), args.report, now.date(), args.set)
    print(counts)
    print({k: out[k] for k in ("answered", "caught", "false_alarms", "trap_keep", "meets_bar")})
    print(log.summary())
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
