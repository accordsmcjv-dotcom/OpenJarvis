"""API routes for night review, smart recall, and proactive suggestions."""

# fmt: off

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from openjarvis.server.workspace_assist_routes import router as workspace_assist_router

router = APIRouter(prefix="/v1/workspace", tags=["workspace-intelligence"])
router.include_router(workspace_assist_router)


class NightReviewRequest(BaseModel):
    review_date: str
    wins: str = Field(default="", max_length=10000)
    pending: str = Field(default="", max_length=10000)
    tomorrow: str = Field(default="", max_length=10000)


@router.get("/night-reviews")
def list_night_reviews(limit: int = 30):
    from openjarvis.tools.workspace_reflection import get_workspace_reflection_store

    try:
        items = get_workspace_reflection_store().list_reviews(limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("/night-reviews")
def save_night_review(body: NightReviewRequest):
    from openjarvis.tools.workspace_reflection import get_workspace_reflection_store

    try:
        item = get_workspace_reflection_store().save_review(**body.model_dump())
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.get("/recall")
def smart_recall(q: str, limit: int = 30):
    from openjarvis.tools.workspace_reflection import search_workspace_records

    try:
        items = search_workspace_records(q, limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.get("/suggestions")
def proactive_suggestions():
    from openjarvis.tools.workspace_reflection import build_proactive_suggestions

    try:
        items = build_proactive_suggestions()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}

# fmt: on
