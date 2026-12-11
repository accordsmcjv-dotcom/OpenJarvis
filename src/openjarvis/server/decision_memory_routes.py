"""Standalone Decision Memory API."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/decision-memory", tags=["decision-memory"])


class DecisionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    decision: str = Field(min_length=1, max_length=5000)
    context: str = Field(default="", max_length=5000)
    rationale: str = Field(default="", max_length=5000)
    next_step: str = Field(default="", max_length=2000)


@router.get("")
def list_decisions(limit: int = 50, include_completed: bool = True):
    from openjarvis.tools.decision_memory import get_decision_memory_store

    try:
        items = get_decision_memory_store().list(
            limit, include_completed=include_completed
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("")
def save_decision(body: DecisionRequest):
    from openjarvis.tools.decision_memory import get_decision_memory_store

    try:
        return {"item": get_decision_memory_store().save(**body.model_dump())}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{decision_id}/complete")
def complete_decision(decision_id: str):
    from openjarvis.tools.decision_memory import get_decision_memory_store

    if not get_decision_memory_store().complete(decision_id):
        raise HTTPException(
            status_code=404, detail="Decision not found or already completed"
        )
    return {"status": "completed", "decision_id": decision_id}
