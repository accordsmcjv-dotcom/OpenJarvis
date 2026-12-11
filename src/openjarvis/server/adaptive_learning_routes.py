"""Standalone API for user-controlled Adaptive Learning settings and feedback."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/adaptive-learning", tags=["adaptive-learning"])


class AdaptiveProfileRequest(BaseModel):
    enabled: bool = False
    mode: str = "manual"
    preferences: dict = Field(default_factory=dict)


class AdaptiveFeedbackRequest(BaseModel):
    signal: str
    category: str = Field(min_length=1, max_length=500)
    note: str = Field(default="", max_length=500)


@router.get("/profile")
def get_profile():
    from openjarvis.learning.adaptive_learning import get_adaptive_learning_store

    return get_adaptive_learning_store().get_profile()


@router.put("/profile")
def update_profile(body: AdaptiveProfileRequest):
    from openjarvis.learning.adaptive_learning import get_adaptive_learning_store

    try:
        return get_adaptive_learning_store().update_profile(
            enabled=body.enabled, mode=body.mode, preferences=body.preferences
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/feedback")
def record_feedback(body: AdaptiveFeedbackRequest):
    from openjarvis.learning.adaptive_learning import get_adaptive_learning_store

    try:
        item = get_adaptive_learning_store().record_feedback(
            signal=body.signal, category=body.category, note=body.note
        )
        return {"item": item}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/suggestions")
def get_suggestions():
    from openjarvis.learning.adaptive_learning import get_adaptive_learning_store

    return get_adaptive_learning_store().suggestions()


@router.get("/feedback")
def list_feedback(limit: int = Query(default=50, ge=1, le=200)):
    from openjarvis.learning.adaptive_learning import get_adaptive_learning_store

    try:
        items = get_adaptive_learning_store().list_feedback(limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}
