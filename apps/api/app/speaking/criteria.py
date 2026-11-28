"""The four IELTS criteria of one Speaking sitting as plain numbers (specs/speaking/step-5.8.md).

Pure: it pools the numbers the app already makes (5.2 fluency, 5.3a vocabulary and grammar hints)
under IELTS's own headings. Never a band, never a score: each number is in its own unit, or None
when it cannot be measured.
"""

from collections.abc import Callable, Mapping, Sequence
from typing import Any

MIN_FOR_WEAKEST_SECONDS = (
    10.0  # an answer needs this much speech to be picked as the weakest for fluency
)
MAX_EXAMPLES = 3


def _rate(count: float, seconds: float, per: float = 60.0) -> float | None:
    return None if seconds <= 0 else round(count / seconds * per, 2)


def _per_100(count: float, words: float) -> float | None:
    return None if words <= 0 else round(count / words * 100, 2)


def _best(
    items: Sequence[Mapping[str, Any]], key: Callable[[Mapping[str, Any]], float]
) -> Mapping[str, Any] | None:
    """The item with the largest key (the earliest on a tie); None for no items."""
    best: Mapping[str, Any] | None = None
    for a in items:
        if best is None or key(a) > key(best):
            best = a
    return best


def _checked(language: Mapping[str, Any] | None) -> bool:
    return (
        bool(language)
        and language is not None
        and "guard" in language
        and not language.get("skipped")
    )


def _entry(a: Mapping[str, Any], detail: str) -> dict[str, Any]:
    return {
        "id": a["id"],
        "question_id": a["question_id"],
        "part": a["part"],
        "text": a["text"],
        "detail": detail,
    }


def build(answers: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The criteria numbers, examples and weakest answers of one sitting. Each answer is
    {id, question_id, part, text, measures, language}; answers without measures are left out."""
    measured = [a for a in answers if a.get("measures")]
    words = sum(a["measures"].get("words") or 0 for a in measured)
    span = sum(a["measures"].get("speaking_seconds") or 0 for a in measured)
    inside = sum((a["measures"].get("pauses") or {}).get("inside_clause", 0) for a in measured)
    between = sum((a["measures"].get("pauses") or {}).get("between_clauses", 0) for a in measured)
    long = sum((a["measures"].get("pauses") or {}).get("long", 0) for a in measured)
    fillers = sum((a["measures"].get("fillers") or {}).get("count", 0) for a in measured)
    run = (
        max((a["measures"].get("longest_run") or {}).get("words", 0) for a in measured)
        if measured
        else 0
    )

    checked = [a for a in measured if _checked(a.get("language"))]
    cwords = sum(a["measures"].get("words") or 0 for a in checked)
    repeats = sum(len(a["language"].get("repeats") or []) for a in checked)
    vocab = [(a, a["language"].get("vocabulary") or {}) for a in checked]
    vwords = sum(v.get("words") or 0 for _, v in vocab)

    def weighted(key: str) -> float | None:
        parts = [(v.get("words") or 0, v[key]) for _, v in vocab if v.get(key) is not None]
        total = sum(w for w, _ in parts)
        return None if total <= 0 else round(sum(w * x for w, x in parts) / total, 3)

    with_hints = [a for a in checked if a["language"].get("hints") is not None]
    hwords = sum(a["measures"].get("words") or 0 for a in with_hints)
    grammar = sum(1 for a in with_hints for h in a["language"]["hints"] if h["kind"] != "ending")
    endings = sum(1 for a in with_hints for h in a["language"]["hints"] if h["kind"] == "ending")

    return {
        "answers": len(measured),
        "checked_answers": len(checked),
        "words": words,
        "speaking_seconds": round(span, 1),
        "fluency": {
            "speech_rate": _rate(words, span),
            "pauses_inside_per_minute": _rate(inside, span),
            "pauses_between_per_minute": _rate(between, span),
            "long_pauses": long,
            "fillers_per_100_words": _per_100(fillers, words),
            "repeats_per_100_words": _per_100(repeats, cwords) if checked else None,
            "longest_run_words": run,
        },
        "vocabulary": {
            "mtld": weighted("mtld"),
            "beyond_b1_share": weighted("beyond_b1_share"),
            "unknown_share": weighted("unknown_share"),
            "words": vwords,
        },
        "grammar": {
            "hints_per_100_words": _per_100(grammar, hwords) if with_hints else None,
            "endings_per_100_words": _per_100(endings, hwords) if with_hints else None,
            "words": hwords,
        },
        "pronunciation": None,
        "examples": _examples(measured, checked, with_hints),
        "weakest": _weakest(measured, checked, with_hints),
    }


def _inside_rate(a: Mapping[str, Any]) -> float:
    m = a["measures"]
    return (
        _rate((m.get("pauses") or {}).get("inside_clause", 0), m.get("speaking_seconds") or 0)
        or 0.0
    )


def _hint_counts(a: Mapping[str, Any]) -> tuple[int, float]:
    grammar = sum(1 for h in a["language"]["hints"] if h["kind"] != "ending")
    return grammar, _per_100(grammar, a["measures"].get("words") or 0) or 0.0


def _repeated_most(a: Mapping[str, Any]) -> int:
    return max((r["count"] for r in a["language"]["vocabulary"].get("repeated") or []), default=0)


def _examples(
    measured: Sequence[Mapping[str, Any]],
    checked: Sequence[Mapping[str, Any]],
    with_hints: Sequence[Mapping[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Where each criterion shows most: up to three answers, most first (the earlier on a tie)."""
    fluency = sorted(
        (a for a in measured if (a["measures"].get("pauses") or {}).get("count", 0) > 0),
        key=lambda a: -(a["measures"]["pauses"]["count"]),
    )[:MAX_EXAMPLES]
    grammar = sorted(
        (a for a in with_hints if _hint_counts(a)[0] > 0), key=lambda a: -_hint_counts(a)[0]
    )
    vocabulary = sorted(
        (a for a in checked if _repeated_most(a) > 0), key=lambda a: -_repeated_most(a)
    )
    return {
        "fluency": [_entry(a, f"{a['measures']['pauses']['count']} lần ngắt") for a in fluency],
        "vocabulary": [
            _entry(a, f"lặp {_repeated_most(a)} lần một từ") for a in vocabulary[:MAX_EXAMPLES]
        ],
        "grammar": [_entry(a, f"{_hint_counts(a)[0]} gợi ý") for a in grammar[:MAX_EXAMPLES]],
    }


def _weakest(
    measured: Sequence[Mapping[str, Any]],
    checked: Sequence[Mapping[str, Any]],
    with_hints: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, Any] | None]:
    """The answer to practise first per criterion, by one stated number (the earlier on a tie)."""
    long_enough = [
        a
        for a in measured
        if (a["measures"].get("speaking_seconds") or 0) >= MIN_FOR_WEAKEST_SECONDS
    ]
    fluency = max((a for a in long_enough if _inside_rate(a) > 0), key=_inside_rate, default=None)
    with_mtld = [a for a in checked if a["language"]["vocabulary"].get("mtld") is not None]
    if with_mtld:
        vocab = _best(with_mtld, lambda a: -a["language"]["vocabulary"]["mtld"])
        assert vocab is not None
        why = f"đa dạng từ thấp nhất ({vocab['language']['vocabulary']['mtld']:.0f})"
    else:
        vocab = _best([a for a in checked if _repeated_most(a) > 0], _repeated_most)
        why = "" if vocab is None else f"lặp {_repeated_most(vocab)} lần một từ"
    grammar = max(
        (a for a in with_hints if _hint_counts(a)[0] > 0),
        key=lambda a: _hint_counts(a)[1],
        default=None,
    )
    return {
        "fluency": None
        if fluency is None
        else _entry(fluency, f"{_inside_rate(fluency):.1f} lần ngắt trong mệnh đề mỗi phút"),
        "vocabulary": None if vocab is None else _entry(vocab, why),
        "grammar": None
        if grammar is None
        else _entry(grammar, f"{_hint_counts(grammar)[1]:.1f} gợi ý mỗi 100 từ"),
        "pronunciation": None,
    }
