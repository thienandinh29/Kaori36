"""A trial band range for three Speaking criteria, read by a model and checked by code (step 5.11).

Spec: specs/speaking/step-5.11.md. Owner's decision, 28 Nov 2026, replacing "never shown": the model
reads the questions, the machine transcripts, the official band descriptors and the software's
counts, and may return, for Fluency and Coherence, Lexical Resource and Grammatical Range and
Accuracy only, a RANGE of 0.5 to 1 band with the words it rests on. Code keeps a criterion only if
the range is well formed and at least one quote is an exact substring of an answer's transcript.
Never an overall band, never Pronunciation (the model cannot hear), never a single point, never
evidence, never in the progress study. The rest of this module measures it: how much runs differ,
and how often the rater's own band falls inside the range.

    uv run python -m app.speaking.estimate compare --learner ID [--out PATH]
"""

import argparse
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field

from app.config import REPO_ROOT
from app.evalkit.stats import clopper_pearson
from app.writing.feedback import DATA_RULE, MIN_QUOTE_WORDS, _norm

DESCRIPTORS = REPO_ROOT / "data" / "speaking" / "estimate" / "descriptors.yaml"
CONSENT = "speaking-estimate-v1"  # the notice's version (messages/vi.ts); a draft wording
CRITERIA = ("fc", "lr", "gra")
MIN_SPEECH_SECONDS = 120.0  # assumption: less than two minutes of speech is too little to rate
MAX_RUNS = 3  # per test: to see how far the number moves, not to shop for a better one
LOWEST, HIGHEST = 4.0, 9.0
MIN_WIDTH, MAX_WIDTH = 0.5, 1.0
MAX_QUOTES = 3
WARN_AFTER = 3  # rated tests before the warning can show
WARN_MISSES = 2  # tests on which the AI missed the rater (at least two of three criteria)
DEFAULT_OUT = REPO_ROOT / "data" / "private" / "speaking-estimates.json"
_OFF_LIMITS = re.compile(r"overall|pronunciation|phát âm|accent|giọng|band tổng|điểm tổng", re.I)


class CriterionOut(BaseModel):
    model_config = ConfigDict(extra="ignore")
    low: float
    high: float
    reason_vi: str = Field(min_length=10, max_length=600)
    quotes: list[str] = Field(min_length=1, max_length=6)


class EstimateOut(BaseModel):
    """What the model must return. Anything else it adds (an overall band) is ignored."""

    model_config = ConfigDict(extra="ignore")
    fc: CriterionOut
    lr: CriterionOut
    gra: CriterionOut


@cache
def descriptors(path: Path = DESCRIPTORS) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    out: dict[str, Any] = raw
    return out


def _descriptor_text() -> str:
    d = descriptors()
    lines = []
    for key in CRITERIA:
        c = d["criteria"][key]
        lines.append(f"{key} = {c['name']}")
        for band in sorted(c["bands"], reverse=True):
            lines.append(f"  Band {band}: {' '.join(str(c['bands'][band]).split())}")
    notes = " ".join(d["notes"])
    return "\n".join(lines) + f"\nNotes from the descriptors: {notes}"


def system() -> str:
    return (
        "You are an experienced, strict IELTS Speaking examiner estimating a Vietnamese learner's "
        "bands from a MACHINE TRANSCRIPT of a whole practice test (Parts 1 to 3) and counts the "
        "software measured from the audio. You did not hear the speech: the recogniser may have "
        "mis-heard, punctuated or tidied the words, so never judge spelling, capital letters, "
        "punctuation or a missing word ending (-s, -ed), and treat nonsense words as mishearings. "
        "Estimate ONLY fc (Fluency and coherence), lr (Lexical resource) and gra (Grammatical "
        "range "
        "and accuracy) with the official band descriptors below. Never estimate or mention "
        "pronunciation, accent or an overall band: you cannot hear, and no overall is wanted. "
        "Rules: "
        "a candidate must fully fit the positive features of a band; the rating is the average "
        "performance across all parts; be strict and, when torn between two bands, give the lower "
        "range; repeat the words you rely on from the transcript, never invent any. For each of "
        "fc, "
        "lr and gra return a RANGE: low and high in steps of 0.5 between 4 and 9 (say 4 for 4 or "
        "below), high minus low at least 0.5 and at most 1.0, never a single number; reason_vi: "
        "two "
        "or three simple sentences in Vietnamese, addressing the learner as 'bạn', saying which "
        "descriptor lines the answers meet and which they miss; quotes: 1 to 3 pieces copied "
        "EXACTLY from the transcript, each at least 3 words, that your reason rests on. For fc use "
        "the counts too (pauses, fillers, repeats, speech rate are measured by software, not "
        "guessed). Return JSON only with the keys fc, lr, gra.\n\n"
        "OFFICIAL BAND DESCRIPTORS (IELTS):\n" + _descriptor_text() + DATA_RULE
    )


def _facts(c: Mapping[str, Any]) -> str:
    f, v, g = c["fluency"], c["vocabulary"], c["grammar"]

    def n(x: Any, unit: str = "") -> str:
        return "not measured" if x is None else f"{x}{unit}"

    return (
        "Software counts over the whole test ("
        f"{c['words']} words, {c['speaking_seconds']} s of speech):\n"
        f"- speech rate {n(f['speech_rate'], ' words/min')}; pauses inside a clause "
        f"{n(f['pauses_inside_per_minute'], '/min')}, between clauses "
        f"{n(f['pauses_between_per_minute'], '/min')}, long pauses (2 s or more) "
        f"{f['long_pauses']}\n"
        f"- fillers {n(f['fillers_per_100_words'], ' per 100 words')}; repeated words or phrases "
        f"{n(f['repeats_per_100_words'], ' per 100 words')}; longest run without a pause "
        f"{f['longest_run_words']} words\n"
        f"- vocabulary: MTLD {n(v['mtld'])}, share of words above B1 {n(v['beyond_b1_share'])}, "
        f"share not in the word list {n(v['unknown_share'])}\n"
        "- grammar hints from a tool (may be wrong): "
        f"{n(g['hints_per_100_words'], ' per 100 words')}, "
        "possible missing -s/-ed endings (may be the recogniser) "
        f"{n(g['endings_per_100_words'], ' per 100 words')}"
    )


def prompt(answers: Sequence[Mapping[str, Any]], counts: Mapping[str, Any]) -> str:
    """The user message: the answers by part, and what the software counted."""
    blocks = []
    for a in answers:
        blocks.append(f"[Part {a['part']}] Question: {a['question']}\nTranscript: {a['text']}")
    return (
        _facts(counts) + "\n\nThe test, between <<< and >>>:\n<<<\n" + "\n\n".join(blocks) + "\n>>>"
    )


def eligible(answers: Sequence[Mapping[str, Any]]) -> str | None:
    """Why a test cannot be estimated (a Vietnamese sentence), or None. Answers carry `part`,
    `text` (the transcript or None) and `speaking_seconds`."""
    said = [a for a in answers if a.get("text")]
    if {1, 2, 3} - {a["part"] for a in said}:
        return "Cần đủ cả ba phần của bài thi, mỗi phần có ít nhất một câu đã được máy chép lại."
    seconds = sum(a.get("speaking_seconds") or 0 for a in said)
    if seconds < MIN_SPEECH_SECONDS:
        return "Bài thi có quá ít lời nói (dưới 2 phút) để ước lượng."
    return None


@dataclass(frozen=True)
class Checked:
    criteria: dict[str, dict[str, Any] | None]
    dropped: dict[str, str]


def _valid_range(low: float, high: float) -> bool:
    half = all(abs(x * 2 - round(x * 2)) < 1e-9 for x in (low, high))
    return (
        half
        and LOWEST <= low < high <= HIGHEST
        and MIN_WIDTH - 1e-9 <= high - low <= MAX_WIDTH + 1e-9
    )


def check(out: EstimateOut, answers: Sequence[Mapping[str, Any]]) -> Checked:
    """Keep a criterion only with a well-formed range, a reason that stays on its three criteria
    and at least one quote that is an exact substring of an answer's transcript."""
    texts = [(a["question_id"], _norm(a["text"])) for a in answers if a.get("text")]
    kept: dict[str, dict[str, Any] | None] = {}
    dropped: dict[str, str] = {}
    for key in CRITERIA:
        c: CriterionOut = getattr(out, key)
        if not _valid_range(c.low, c.high):
            kept[key], dropped[key] = None, "range"
            continue
        if _OFF_LIMITS.search(c.reason_vi):
            kept[key], dropped[key] = None, "reason"
            continue
        quotes: list[dict[str, str]] = []
        for q in c.quotes:
            nq = _norm(q)
            if len(nq.split()) < MIN_QUOTE_WORDS:
                continue
            where = next((qid for qid, t in texts if nq in t), None)
            if where is not None and all(x["quote"] != nq for x in quotes):
                quotes.append({"quote": nq, "question_id": where})
        if not quotes:
            kept[key], dropped[key] = None, "no_quote"
            continue
        kept[key] = {
            "low": c.low,
            "high": c.high,
            "reason": " ".join(c.reason_vi.split()),
            "quotes": quotes[:MAX_QUOTES],
        }
    return Checked(kept, dropped)


# --- what is measured ---------------------------------------------------------------------------


def inside(estimate: Mapping[str, Any] | None, band: float) -> bool | None:
    """Whether a rater's band lies inside one criterion's range (None when not shown)."""
    if not estimate:
        return None
    return float(estimate["low"]) <= band <= float(estimate["high"])


def missed(result: Mapping[str, Any], bands: Mapping[str, int]) -> bool:
    """A test the AI missed: the rater's band is outside the range on at least two of the criteria
    that were shown."""
    outcomes = [inside(result["criteria"].get(k), bands[k]) for k in CRITERIA if k in bands]
    shown = [o for o in outcomes if o is not None]
    return sum(1 for o in shown if not o) >= 2


def comparison(pairs: Sequence[tuple[Mapping[str, Any], Mapping[str, int]]]) -> dict[str, Any]:
    """The AI's latest ranges against the rater's own bands, test by test (oldest first).

    Per criterion: how many rater bands fall inside the range (an exact 95% interval) and the
    mean of
    range midpoint minus rater band (positive: the AI is the more generous). `warning` is true once
    WARN_AFTER tests are rated and the AI missed on WARN_MISSES or more of the first WARN_AFTER.
    """
    per: dict[str, Any] = {}
    for key in CRITERIA:
        rows = [
            (r["criteria"][key], b[key]) for r, b in pairs if r["criteria"].get(key) and key in b
        ]
        k = sum(1 for e, band in rows if inside(e, band))
        n = len(rows)
        low, high = clopper_pearson(k, n) if n else (None, None)
        bias = (
            round(sum((e["low"] + e["high"]) / 2 - band for e, band in rows) / n, 2) if n else None
        )
        per[key] = {
            "n": n,
            "inside": k,
            "share": None if not n else round(k / n, 3),
            "low": None if low is None else round(low, 3),
            "high": None if high is None else round(high, 3),
            "bias": bias,
        }
    first = pairs[:WARN_AFTER]
    misses = sum(1 for r, b in first if missed(r, b))
    return {
        "tests": len(pairs),
        "criteria": per,
        "missed_of_first": misses,
        "warning": len(pairs) >= WARN_AFTER and misses >= WARN_MISSES,
    }


def spread(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """How much repeated runs on one test differ: per criterion, the largest midpoint minus the
    smallest over the runs that showed that criterion."""
    out: dict[str, Any] = {"runs": len(runs)}
    for key in CRITERIA:
        mids = [
            (r["criteria"][key]["low"] + r["criteria"][key]["high"]) / 2
            for r in runs
            if r["criteria"].get(key)
        ]
        out[key] = round(max(mids) - min(mids), 2) if len(mids) >= 2 else None
    return out


def collect(
    conn: Any, learner: str
) -> tuple[list[tuple[Mapping[str, Any], Mapping[str, int]]], list[dict[str, Any]], int]:
    """The learner's estimated tests, oldest first: (latest done run, the rater's latest bands) for
    each one a rater has marked, the run spread of each test, and how many tests were estimated."""
    from app.services import speaking_rating

    sittings = conn.execute(
        "select distinct t.id::text, t.started_at from speaking_tests t "
        "join speaking_estimates e on e.sitting_id=t.id and e.status='done' "
        "where t.learner_id::text=%s order by t.started_at",
        (learner,),
    ).fetchall()
    pairs: list[tuple[Mapping[str, Any], Mapping[str, int]]] = []
    spreads: list[dict[str, Any]] = []
    for sitting, _ in sittings:
        runs = [
            r[0]
            for r in conn.execute(
                "select result from speaking_estimates where sitting_id::text=%s and "
                "status='done' order by run_no",
                (sitting,),
            ).fetchall()
        ]
        spreads.append({"sitting": sitting, **spread(runs)})
        marks = speaking_rating.reviews(conn, sitting)
        if marks:
            pairs.append((runs[-1], marks[-1]["bands"]))
    return pairs, spreads, len(sittings)


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - database
    import psycopg

    from app.config import get_settings

    parser = argparse.ArgumentParser(prog="python -m app.speaking.estimate")
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare", help="the trial ranges against the rater's bands, and run spread")
    c.add_argument("--learner", required=True)
    c.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    with psycopg.connect(get_settings().database_url) as conn:
        pairs, spreads, estimated = collect(conn, args.learner)
    out = {
        "tests_estimated": estimated,
        "tests_rated": len(pairs),
        "comparison": comparison(pairs),
        "run_spread": spreads,
        "note": (
            "N-of-1: the owner's own tests and one rater's bands. Inside = the rater's whole band "
            "lies in the AI's range. Bias = range midpoint minus the rater's band (positive: the "
            "AI is the more generous). Interval: exact 95%."
        ),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
