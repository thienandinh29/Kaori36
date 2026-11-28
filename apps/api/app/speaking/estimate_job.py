"""The worker step for the trial Speaking range (specs/speaking/step-5.11.md).

One queued run per call: claim it, read the sitting, call the model with no transaction open, check
the ranges and quotes, store the result or the reason it failed. A model that is not configured, a
spent budget and any other failure all end as `failed` with a message the page shows. A `working`
row left by a stopped worker is queued again when the worker starts.
"""

import logging
from typing import Any, Protocol
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app.speaking import criteria
from app.speaking.estimate import EstimateOut, check, eligible, prompt, system

logger = logging.getLogger(__name__)

NO_MODEL = "Ước lượng bằng AI chưa được bật trên máy chủ này."
BUDGET = "Hôm nay đã dùng hết lượt gọi AI. Mai thử lại nhé."
FAILED = "Chưa tạo được ước lượng lúc này. Bạn thử lại sau nhé."
EMPTY = (
    "AI chưa đưa ra được khoảng nào có trích dẫn khớp với bản chép, nên không có gì để hiển thị."
)


class Model(Protocol):
    def complete[T: BaseModel](
        self, learner: UUID, task: str, system: str, user: str, schema: type[T]
    ) -> T: ...

    last_model: str


def requeue_stuck(database_url: str) -> int:
    """Runs left `working` by a stopped worker are queued again."""
    with psycopg.connect(database_url) as conn:
        return conn.execute(
            "update speaking_estimates set status='queued' where status='working'"
        ).rowcount


def answers_of(conn: psycopg.Connection[Any], sitting: UUID) -> list[dict[str, Any]]:
    rows = conn.execute(
        "select id,question_id,part,question,transcript_status,transcript,measures,language "
        "from speaking_answers where sitting_id=%s order by part, recorded_at",
        (sitting,),
    ).fetchall()
    out = []
    for r in rows:
        said = r[4] == "done" and r[5]
        out.append(
            {
                "id": str(r[0]),
                "question_id": r[1],
                "part": r[2],
                "question": r[3],
                "text": str(r[5].get("text", "")).strip() if said else None,
                "speaking_seconds": (r[6] or {}).get("speaking_seconds") or 0,
                "measures": r[6],
                "language": r[7],
            }
        )
    return out


def process_next_estimate(database_url: str, model: Model | None) -> bool:
    """Run the oldest queued estimate; False when there is none."""
    from app.writing.model_calls import BudgetExceeded

    with psycopg.connect(database_url) as conn, conn.transaction():
        row = conn.execute(
            "select id, sitting_id, learner_id from speaking_estimates where status='queued' "
            "order by requested_at, id limit 1 for update skip locked"
        ).fetchone()
        if row is None:
            return False
        run, sitting, learner = row
        conn.execute("update speaking_estimates set status='working' where id=%s", (run,))
        answers = answers_of(conn, sitting)
    result: dict[str, Any]
    why_not = eligible(answers)
    if model is None:
        result = {"failed": NO_MODEL}
    elif why_not is not None:
        result = {"failed": why_not}
    else:
        used = [a for a in answers if a["text"]]
        counts = criteria.build(
            [
                {
                    "id": a["id"],
                    "question_id": a["question_id"],
                    "part": a["part"],
                    "text": a["question"],
                    "measures": a["measures"],
                    "language": a["language"],
                }
                for a in used
            ]
        )
        try:
            out = model.complete(
                learner,
                "speaking_estimate",
                system(),
                prompt(used, counts),
                EstimateOut,
            )
            checked = check(out, used)
            shown = [k for k, v in checked.criteria.items() if v]
            result = (
                {
                    "criteria": checked.criteria,
                    "dropped": checked.dropped,
                    "model": model.last_model,
                }
                if shown
                else {"failed": EMPTY, "dropped": checked.dropped}
            )
        except BudgetExceeded:
            result = {"failed": BUDGET}
        except Exception:
            logger.exception("speaking estimate failed", extra={"estimate_id": str(run)})
            result = {"failed": FAILED}
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "update speaking_estimates set status=%s, result=%s, finished_at=now() where id=%s",
            ("failed" if "failed" in result else "done", Jsonb(result), run),
        )
    return True
