"""Standalone API routes for the user-controlled Life Context Engine."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from openjarvis.life_context_engine import LifeContextStore

router = APIRouter(prefix="/v1/life-context", tags=["life-context"])


class LifeContextCreateRequest(BaseModel):
    category: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=5000)
    source: str = Field(default="", max_length=120)
    expires_at: float | None = None


def _store(request: Request) -> LifeContextStore:
    store = getattr(request.app.state, "life_context_engine_store", None)
    if store is None:
        path = Path(
            os.environ.get(
                "OPENJARVIS_LIFE_CONTEXT_DB",
                str(Path.home() / ".openjarvis" / "life_context_engine.sqlite3"),
            )
        )
        store = LifeContextStore(path)
        request.app.state.life_context_engine_store = store
    return store


@router.post("/entries")
def create_entry(body: LifeContextCreateRequest, request: Request):
    """Save a context entry explicitly submitted by the user."""
    try:
        entry = _store(request).add(**body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"entry": entry.__dict__}


@router.get("/entries")
def list_entries(
    request: Request,
    category: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
):
    try:
        entries = _store(request).list_entries(category=category, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"entries": [entry.__dict__ for entry in entries], "count": len(entries)}


@router.get("/search")
def search_entries(
    request: Request,
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(default=50, ge=1, le=200),
):
    try:
        entries = _store(request).search(q, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"entries": [entry.__dict__ for entry in entries], "count": len(entries)}


@router.delete("/entries/{entry_id}")
def delete_entry(entry_id: str, request: Request):
    if not _store(request).delete(entry_id):
        raise HTTPException(status_code=404, detail="Life context entry not found")
    return {"deleted": True, "entry_id": entry_id}


@router.delete("/entries")
def clear_entries(request: Request):
    return {"deleted": _store(request).clear()}
