"""Dedicated read API for the independent Learning Log feature."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/learning", tags=["learning-log"])


@router.get("/log")
def learning_log(limit: int = Query(default=50, ge=1, le=200)):
    """Return recent learning-cycle outcomes from the Learning Log database."""
    from openjarvis.learning.learning_log import get_learning_log_store

    try:
        runs = get_learning_log_store().list_runs(limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.warning("Failed to load Learning Log: %s", exc)
        raise HTTPException(status_code=500, detail="Learning Log unavailable") from exc
    return {"runs": runs, "count": len(runs)}
