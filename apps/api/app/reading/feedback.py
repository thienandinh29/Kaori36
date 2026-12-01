"""Learner-facing explanations and trap codes for bank Reading/Listening answers (step 4.3g, CP4b).

Spec: specs/listening-reading/step-4.3g.md and spec.md ("Why the wrong answer tempted you").

Pure functions decide:
- code-computed traps for wrong T/F/NG, completion, and swapped-heading answers (`code_trap`);
- whether a stored `reading_explanations` row may be served (status 'verified', passage and item
  fingerprints match, and not flagged by this learner);
- wrong-option and unused-heading explanations remapped into the fixed shuffled order the learner
  saw (`presented(item)`), exposing a trap name ONLY when `trap_checked` is true (`shown_trap`).

No model is called here, and nothing here changes grading or BKT evidence.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, TypeGuard

import psycopg

from app.graders.typed import normalise
from app.reading.explain import HEADING_TRAPS, MCQ_TRAPS, ReadingItem, item_sha256, shown_trap
from app.reading.items import TFNG_ANSWERS, Completion, Headings, Mcq, Tfng, to_presented
from app.reading.own_test import completion_trap
from app.reading.pipeline import sha256 as passage_sha256
from app.writing.analysis import words


@dataclass(frozen=True)
class StoredExplanation:
    """One row of `reading_explanations`, plus whether this learner flagged it."""

    status: str
    passage_sha256: str
    item_sha256: str
    explanation: dict[str, Any] | None
    flagged: bool = False


@dataclass(frozen=True)
class Feedback:
    """What an answer result carries: the closed trap code and the eligible explanation, if any."""

    trap: str | None
    explanation: dict[str, Any] | None


def _is_int(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def code_trap(item: ReadingItem, stored_answer: Any, correct: bool) -> str | None:
    """Deterministic trap code for a wrong T/F/NG, completion, or swapped-heading answer."""
    if correct or stored_answer is None:
        return None
    if isinstance(item, Tfng):
        raw = str(stored_answer).strip()
        if not raw:
            return None
        chosen = TFNG_ANSWERS.get(normalise(raw).replace("-", " "))
        if chosen in ("true", "false", "not_given") and chosen != item.key:
            return f"{chosen}_for_{item.key}"
        return None
    if isinstance(item, Completion):
        raw = str(stored_answer).strip()
        if not raw:
            return None
        if len(words(raw)) > item.max_words:
            return "too_many_words"
        return completion_trap(raw, item.accepted)
    if isinstance(item, Headings) and isinstance(stored_answer, dict):
        used = set(item.key.values())
        for p in sorted(item.key):
            chosen_h = stored_answer.get(p)
            if chosen_h == item.key[p]:
                continue
            if _is_int(chosen_h) and chosen_h in used:
                return "wrong_part"
    return None


def _eligible(item: ReadingItem, passage: str, stored: StoredExplanation | None) -> bool:
    return (
        stored is not None
        and not stored.flagged
        and stored.status == "verified"
        and stored.explanation is not None
        and stored.passage_sha256 == passage_sha256(passage)
        and stored.item_sha256 == item_sha256(item)
    )


def _public_part(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "option": entry["option"],
        "trap": entry["trap"],
        "why_vi": entry["why_vi"],
        "quotes": entry["quotes"],
    }


def _mcq_parts(item: Mcq, raw_wrong: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for w in raw_wrong:
        idx = w.get("index")
        if not _is_int(idx) or not 0 <= idx < len(item.options):
            continue
        shown_idx = to_presented(item, idx)
        if not _is_int(shown_idx):
            continue
        assert isinstance(shown_idx, int)
        entries.append(
            {
                "shown_idx": shown_idx,
                "stored_idx": idx,
                "option": f"{'ABCD'[shown_idx]}. {w['option']}",
                "trap": _checked_trap(w, MCQ_TRAPS),
                "why_vi": str(w["why_vi"]),
                "quotes": [str(q) for q in w.get("quotes") or ()],
            }
        )
    entries.sort(key=lambda e: e["shown_idx"])
    return entries


def _heading_parts(item: Headings, raw_wrong: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for w in raw_wrong:
        idx = w.get("index")
        if not _is_int(idx) or not 0 <= idx < len(item.headings):
            continue
        mapped = to_presented(item, {0: idx})
        if not isinstance(mapped, dict) or not _is_int(mapped.get(0)):
            continue
        shown_idx = int(mapped[0])
        entries.append(
            {
                "shown_idx": shown_idx,
                "stored_idx": idx,
                "option": f"{shown_idx + 1}. {w['option']}",
                "trap": _checked_trap(w, HEADING_TRAPS),
                "why_vi": str(w["why_vi"]),
                "quotes": [str(q) for q in w.get("quotes") or ()],
            }
        )
    entries.sort(key=lambda e: e["shown_idx"])
    return entries


def _checked_trap(part: dict[str, Any], allowed: tuple[str, ...]) -> str | None:
    trap = shown_trap(part) if part.get("trap_checked") is True else None
    return trap if trap in allowed else None


def build_feedback(
    item: ReadingItem,
    passage: str,
    stored_answer: Any,
    correct: bool,
    stored: StoredExplanation | None,
) -> Feedback:
    """Build the trap code and learner-facing explanation for one graded answer."""
    base_trap = code_trap(item, stored_answer, correct)
    if not _eligible(item, passage, stored):
        return Feedback(trap=base_trap, explanation=None)
    assert stored is not None and stored.explanation is not None
    raw = stored.explanation
    key_raw = raw["key"]
    key_block = {
        "why_vi": str(key_raw["why_vi"]),
        "quotes": [str(q) for q in key_raw.get("quotes") or ()],
    }
    raw_wrong = raw.get("wrong") or ()

    if isinstance(item, Mcq):
        entries = _mcq_parts(item, raw_wrong)
        chosen_entry: dict[str, Any] | None = None
        if not correct and _is_int(stored_answer):
            chosen_entry = next((e for e in entries if e["stored_idx"] == stored_answer), None)
        chosen = _public_part(chosen_entry) if chosen_entry is not None else None
        others = [
            _public_part(e)
            for e in entries
            if chosen_entry is None or e["stored_idx"] != chosen_entry["stored_idx"]
        ]
        trap = chosen["trap"] if chosen is not None else None
        return Feedback(
            trap=trap, explanation={"key": key_block, "chosen": chosen, "others": others}
        )

    if isinstance(item, Headings):
        entries = _heading_parts(item, raw_wrong)
        by_stored = {e["stored_idx"]: e for e in entries}
        chosen_entry = None
        if not correct and base_trap is None and isinstance(stored_answer, dict):
            for p in sorted(item.key):
                ch = stored_answer.get(p)
                if ch == item.key[p] or not _is_int(ch):
                    continue
                if ch in by_stored:
                    chosen_entry = by_stored[ch]
                    break
        chosen = _public_part(chosen_entry) if chosen_entry is not None else None
        others = [
            _public_part(e)
            for e in entries
            if chosen_entry is None or e["stored_idx"] != chosen_entry["stored_idx"]
        ]
        return Feedback(
            trap=chosen["trap"] if chosen is not None else base_trap,
            explanation={"key": key_block, "chosen": chosen, "others": others},
        )

    # T/F/NG and completion: key explanation from the bank, trap from code.
    return Feedback(trap=base_trap, explanation={"key": key_block, "chosen": None, "others": []})


def load_explanations(
    conn: psycopg.Connection[Any], learner: Any, item_ids: Sequence[str]
) -> dict[str, StoredExplanation]:
    """Fetch stored explanations and this learner's flags for `item_ids` in one query."""
    ids = list(dict.fromkeys(item_ids))
    if not ids:
        return {}
    rows = conn.execute(
        "select e.item_id, e.status, e.passage_sha256, e.item_sha256, e.explanation, "
        "(f.id is not null) as flagged "
        "from reading_explanations e "
        "left join reading_explanation_flags f "
        "  on f.item_id = e.item_id and f.learner_id = %s "
        "where e.item_id = any(%s)",
        (learner, ids),
    ).fetchall()
    return {
        item_id: StoredExplanation(status, p_sha, i_sha, explanation, bool(flagged))
        for item_id, status, p_sha, i_sha, explanation, flagged in rows
    }


def flag_explanation(
    conn: psycopg.Connection[Any],
    learner: Any,
    item_id: str,
    reason: str | None,
    now: datetime,
) -> None:
    """Record a learner's Bronze flag on an item's explanation (idempotent per learner + item)."""
    cleaned = reason.strip() if reason and reason.strip() else None
    conn.execute(
        "insert into reading_explanation_flags(learner_id, item_id, reason, flagged_at) "
        "values (%s, %s, %s, %s) "
        "on conflict (learner_id, item_id) do nothing",
        (learner, item_id, cleaned, now),
    )
