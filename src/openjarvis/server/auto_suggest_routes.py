"""Independent Auto-suggest API."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from openjarvis.tools.auto_suggest import (
    get_auto_suggest_store,
    rank_suggestions,
)

router = APIRouter(prefix="/v1/auto-suggest", tags=["auto-suggest"])


class SuggestionInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    details: str = Field(default="", max_length=3000)
    due_at: str = Field(default="", max_length=40)
    priority: int = Field(default=50, ge=0, le=100)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("title must not be blank")
        return value


@router.get("")
def list_suggestions(limit: int = 50):
    try:
        items = rank_suggestions(get_auto_suggest_store().list(limit=limit))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("")
def add_suggestion(body: SuggestionInput):
    try:
        item = get_auto_suggest_store().add(**body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.post("/{suggestion_id}/dismiss")
def dismiss_suggestion(suggestion_id: str):
    if not get_auto_suggest_store().dismiss(suggestion_id):
        raise HTTPException(
            status_code=404, detail="Suggestion not found or already inactive"
        )
    return {"status": "dismissed", "suggestion_id": suggestion_id}


@router.post("/{suggestion_id}/complete")
def complete_suggestion(suggestion_id: str):
    if not get_auto_suggest_store().complete(suggestion_id):
        raise HTTPException(
            status_code=404, detail="Suggestion not found or already inactive"
        )
    return {"status": "completed", "suggestion_id": suggestion_id}
