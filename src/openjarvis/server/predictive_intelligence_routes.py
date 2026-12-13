"""API routes for the independent, opt-in predictive intelligence feature."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from openjarvis.predictive_intelligence import PredictiveStore

router = APIRouter(
    prefix="/v1/predictive-intelligence", tags=["predictive-intelligence"]
)


class SignalRequest(BaseModel):
    category: str = Field(min_length=1, max_length=80)
    detail: str = Field(min_length=1, max_length=1000)
    confidence: float = Field(default=0.7, ge=0, le=1)


def _store(request: Request) -> PredictiveStore:
    store = getattr(request.app.state, "predictive_intelligence_store", None)
    if store is None:
        path = Path(
            os.environ.get(
                "OPENJARVIS_PREDICTIVE_DB",
                str(Path.home() / ".openjarvis" / "predictive_intelligence.sqlite3"),
            )
        )
        store = PredictiveStore(path)
        request.app.state.predictive_intelligence_store = store
    return store


@router.post("/signals")
def add_signal(body: SignalRequest, request: Request):
    """Record a signal only when the user explicitly submits it."""
    try:
        signal = _store(request).add_signal(body.category, body.detail, body.confidence)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"signal": signal.__dict__}


@router.get("/signals")
def get_signals(
    request: Request, limit: int = Query(default=50, ge=1, le=200)
):
    return {"signals": _store(request).signals(limit)}


@router.get("/suggestions")
def get_suggestions(
    request: Request, limit: int = Query(default=10, ge=1, le=50)
):
    return {"suggestions": _store(request).suggestions(limit)}


@router.delete("/signals/{signal_id}")
def delete_signal(signal_id: str, request: Request):
    if not _store(request).delete_signal(signal_id):
        raise HTTPException(status_code=404, detail="Signal not found")
    return {"deleted": True}


@router.delete("/signals")
def clear_signals(request: Request):
    return {"deleted": _store(request).clear()}
