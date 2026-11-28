"""Record independent test results and report progress (specs/validation/step-v4.md).

    uv run python -m app.progress.cli add --learner ID --skill reading \\
        --paper "Cambridge 18 Test 1" --timed --raw 31/40 --band 7.0 --marked-by answer_key \\
        [--baseline] [--on 2026-11-20]
    uv run python -m app.progress.cli add --learner ID --skill speaking --paper "Mock 1" --timed \\
        --band 6.5 --marked-by trained_rater --criteria fc=7,lr=7,gra=6,p=7
    uv run python -m app.progress.cli from-rater --learner ID --sitting ID
    uv run python -m app.progress.cli schedule --learner ID
    uv run python -m app.progress.cli report --learner ID [--out ../../data/private/progress.json]

Only this package touches `progress_tests` (evaluation data). Results are scores only: never the
paper's questions or answers.
"""

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from app.config import REPO_ROOT
from app.progress.study import (
    SKILLS,
    Result,
    check_criteria,
    parse_criteria,
    report,
    schedule,
    truth_of,
)

KNOWN = 0.9
DEFAULT_OUT = REPO_ROOT / "data" / "private" / "progress-report.json"


def snapshot(conn: psycopg.Connection, learner: str) -> dict[str, Any]:
    """NodeTrail's own estimates now, read-only: mastery per subject and the latest level test."""
    subjects = {
        slug: {"concepts": n, "mean_p_known": round(float(mean), 3), "known": known}
        for slug, n, mean, known in conn.execute(
            "select s.slug, count(*), avg(m.p_known), count(*) filter (where m.p_known >= %s) "
            "from mastery m join concepts c on c.id = m.concept_id "
            "join subjects s on s.id = c.subject_id where m.learner_id::text = %s group by s.slug",
            (KNOWN, learner),
        ).fetchall()
    }
    row = conn.execute(
        "select result, finished_at from level_tests where learner_id::text=%s and result is "
        "not null order by finished_at desc limit 1",
        (learner,),
    ).fetchone()
    level = None
    if row is not None:
        result, at = row
        level = {
            "grammar_level": result.get("grammar_level"),
            "vocab_level": result.get("vocab_level"),
            "finished_at": at.isoformat() if at else None,
        }
    return {"subjects": subjects, "level_test": level}


def add(conn: psycopg.Connection, learner: str, r: Result) -> str:
    if r.skill not in SKILLS:
        raise ValueError(f"skill is one of {SKILLS}")
    truth_of(r.marked_by)  # validates
    if r.raw_k is None and r.band is None:
        raise ValueError("give a raw score, a band, or both")
    criteria = None if r.criteria is None else check_criteria(r.skill, r.marked_by, r.criteria)
    row = conn.execute(
        "insert into progress_tests(learner_id,taken_on,baseline,skill,paper,timed,raw_k,raw_n,"
        "band,marked_by,snapshot,criteria) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
        "returning id::text",
        (learner, r.taken_on, r.baseline, r.skill, r.paper, r.timed, r.raw_k, r.raw_n, r.band,
         r.marked_by, Jsonb(snapshot(conn, learner)),
         None if criteria is None else Jsonb(criteria)),
    ).fetchone()  # fmt: skip
    assert row is not None
    return str(row[0])


def results(conn: psycopg.Connection, learner: str) -> list[Result]:
    rows = conn.execute(
        "select taken_on,skill,paper,timed,marked_by,baseline,raw_k,raw_n,band,snapshot,criteria "
        "from progress_tests where learner_id::text=%s order by taken_on, skill",
        (learner,),
    ).fetchall()
    return [
        Result(t, s, p, timed, m, b, k, n, None if band is None else float(band), snap, crit)
        for t, s, p, timed, m, b, k, n, band, snap, crit in rows
    ]


def from_rater(
    conn: psycopg.Connection, learner: str, sitting: str, reviewer: str | None = None
) -> dict[str, Any]:
    """Enter a rater's marks of a kept Speaking test as one Speaking result (step 5.10).

    The bands are the rater's own: nothing is averaged or rounded here. A label with no overall
    band, or a test already entered, is refused.
    """
    row = conn.execute(
        "select test_id,started_at::date from speaking_tests where id::text=%s "
        "and learner_id::text=%s and mode='exam'",
        (sitting, learner),
    ).fetchone()
    if row is None:
        raise ValueError("that is not this learner's examiner test")
    found = conn.execute(
        "select l.detail,l.labelled_at::date,r.id::text from labels l "
        "join reviewers r on r.id=l.reviewer_id where l.content_type='speaking_test' "
        "and l.content_id=%s and l.aspect='criteria' and l.role='ielts_rater' "
        "and (%s::text is null or r.id::text=%s) order by l.labelled_at desc",
        (sitting, reviewer, reviewer),
    ).fetchall()
    if not found:
        raise ValueError("no rater has marked this test")
    if len({f[2] for f in found}) > 1:
        raise ValueError("more than one rater marked it: say which with --reviewer")
    detail, taken_on, _ = found[0]
    if detail.get("overall") is None:
        raise ValueError("the rater gave no overall band: ask them to add it")
    paper = f"NodeTrail {row[0]} {sitting[:8]}"
    if conn.execute(
        "select 1 from progress_tests where learner_id::text=%s and paper=%s", (learner, paper)
    ).fetchone():
        raise ValueError("this test is already entered")
    r = Result(
        taken_on, "speaking", paper, True, "trained_rater",
        band=float(detail["overall"]), criteria=detail["bands"],
    )  # fmt: skip
    return {"id": add(conn, learner, r), "paper": paper, "band": r.band, "criteria": r.criteria}


def when(conn: psycopg.Connection, learner: str, today: date) -> dict[str, Any]:
    row = conn.execute(
        "select min(taken_on) filter (where baseline), max(taken_on) from progress_tests "
        "where learner_id::text=%s",
        (learner,),
    ).fetchone()
    baseline, last = (None, None) if row is None else row
    return schedule(baseline, last, today)


def _raw(text: str | None) -> tuple[int | None, int | None]:
    if not text:
        return None, None
    k, _, n = text.partition("/")
    return int(k), int(n)


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - database
    from app.config import get_settings

    parser = argparse.ArgumentParser(prog="python -m app.progress.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--learner", required=True)
    a.add_argument("--skill", required=True, choices=SKILLS)
    a.add_argument("--paper", required=True, help="which sample paper or mock (no content)")
    a.add_argument("--timed", action="store_true", help="taken under exam conditions")
    a.add_argument("--raw", help="raw score as k/n, e.g. 31/40")
    a.add_argument("--band", type=float)
    a.add_argument("--marked-by", required=True, choices=("answer_key", "trained_rater", "self"))
    a.add_argument("--baseline", action="store_true")
    a.add_argument("--criteria", help="the rater's four bands, e.g. fc=7,lr=7,gra=6,p=7")
    a.add_argument("--on", type=date.fromisoformat, default=date.today())
    f = sub.add_parser("from-rater", help="enter a rater's marks of a kept Speaking test")
    f.add_argument("--learner", required=True)
    f.add_argument("--sitting", required=True)
    f.add_argument("--reviewer", help="only if more than one rater marked it")
    for name in ("schedule", "report"):
        p = sub.add_parser(name)
        p.add_argument("--learner", required=True)
    sub.choices["report"].add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    with psycopg.connect(get_settings().database_url) as conn:
        if args.cmd == "add":
            k, n = _raw(args.raw)
            try:
                crit = parse_criteria(args.criteria) if args.criteria else None
                r = Result(args.on, args.skill, args.paper, args.timed, args.marked_by,
                           args.baseline, k, n, args.band, criteria=crit)  # fmt: skip
                out: Any = {
                    "id": add(conn, args.learner, r),
                    "next": when(conn, args.learner, args.on),
                }
            except (ValueError, psycopg.errors.IntegrityError) as err:
                parser.error(str(err).splitlines()[0])
        elif args.cmd == "from-rater":
            try:
                out = from_rater(conn, args.learner, args.sitting, args.reviewer)
            except ValueError as err:
                parser.error(str(err))
        elif args.cmd == "schedule":
            out = when(conn, args.learner, date.today())
        else:
            out = report(results(conn, args.learner))
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", "utf-8")
            print(f"written to {args.out} (private: keep it out of git)")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
