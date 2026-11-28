"""Routes for the reviewer portal (specs/validation/step-v2.md).

The token is a header, never a URL.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Header, Path, Response

from app.services.review_portal import PortalLabel, ReviewPortal

Token = Annotated[str | None, Header(alias="X-Reviewer-Token", max_length=100)]
BatchId = Annotated[str, Path(max_length=36)]


def create_router(portal: ReviewPortal) -> APIRouter:
    router = APIRouter(tags=["validation"])

    @router.get("/review/me")
    def me(token: Token = None) -> dict[str, Any]:
        return portal.me(token)

    @router.get("/review/batches/{batch_id}/next")
    def next_item(batch_id: BatchId, token: Token = None) -> dict[str, Any]:
        return portal.next(token, batch_id)

    @router.post("/review/batches/{batch_id}/items/{content_id}")
    def label(
        batch_id: BatchId,
        content_id: Annotated[str, Path(max_length=200)],
        body: PortalLabel,
        token: Token = None,
    ) -> dict[str, Any]:
        return portal.label(token, batch_id, content_id, body)

    @router.get("/review/batches/{batch_id}/items/{content_id}/audio")
    def audio(
        batch_id: BatchId,
        content_id: Annotated[str, Path(max_length=200)],
        token: Token = None,
    ) -> Response:
        return Response(
            portal.audio(token, batch_id, content_id),
            media_type="audio/wav",
            headers={"Cache-Control": "no-store"},
        )

    @router.get("/review/batches/{batch_id}/items/{content_id}/answers/{answer_id}/audio")
    def answer_audio(
        batch_id: BatchId,
        content_id: Annotated[str, Path(max_length=36)],
        answer_id: Annotated[str, Path(max_length=36)],
        token: Token = None,
    ) -> Response:
        return Response(
            portal.answer_audio(token, batch_id, content_id, answer_id),
            media_type="audio/wav",
            headers={"Cache-Control": "no-store"},
        )

    return router
