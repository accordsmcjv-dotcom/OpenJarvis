"""API for the user-controlled Risk & Mistake Predictor."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from openjarvis.risk_mistake_predictor import RiskStore

router = APIRouter(prefix="/v1/risk-mistake-predictor", tags=["risk-mistake-predictor"])


class AssessmentRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    details: str = Field(default="", max_length=2000)
    likelihood: int = Field(default=3, ge=1, le=5)
    impact: int = Field(default=3, ge=1, le=5)
    owner: str = Field(default="", max_length=300)
    deadline: str = Field(default="", max_length=300)
    budget: str = Field(default="", max_length=300)
    dependencies: str = Field(default="", max_length=300)
    backup_plan: str = Field(default="", max_length=300)
    confirmation: str = Field(default="", max_length=300)


class StatusRequest(BaseModel):
    status: str = Field(pattern="^(open|reviewed|resolved)$")


def _store(request: Request) -> RiskStore:
    store = getattr(request.app.state, "risk_mistake_store", None)
    if store is None:
        path = Path(
            os.environ.get(
                "OPENJARVIS_RISK_MISTAKE_DB",
                str(Path.home() / ".openjarvis" / "risk_mistake_predictor.sqlite3"),
            )
        )
        store = RiskStore(path)
        request.app.state.risk_mistake_store = store
    return store


@router.post("/assessments")
def create_assessment(body: AssessmentRequest, request: Request):
    try:
        return {"assessment": _store(request).create(**body.model_dump())}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/assessments")
def list_assessments(
    request: Request,
    status: str = Query(default="all"),
    limit: int = Query(default=100, ge=1, le=200),
):
    try:
        items = _store(request).list(status=status, limit=limit)
        return {"assessments": items, "count": len(items)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.patch("/assessments/{item_id}")
def update_assessment_status(item_id: str, body: StatusRequest, request: Request):
    try:
        if not _store(request).set_status(item_id, body.status):
            raise HTTPException(status_code=404, detail="Assessment not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"updated": True, "id": item_id, "status": body.status}


@router.delete("/assessments/{item_id}")
def delete_assessment(item_id: str, request: Request):
    if not _store(request).delete(item_id):
        raise HTTPException(status_code=404, detail="Assessment not found")
    return {"deleted": True, "id": item_id}


@router.delete("/assessments")
def clear_assessments(request: Request):
    return {"deleted": _store(request).clear()}
