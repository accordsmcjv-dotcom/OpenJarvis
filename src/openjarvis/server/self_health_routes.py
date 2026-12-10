"""Dedicated API for SHIVAM self-health checks and history."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request

from openjarvis.self_health_monitor import SelfHealthMonitor

router = APIRouter(prefix="/v1/self-health", tags=["self-health"])


def _monitor(request: Request) -> SelfHealthMonitor:
    monitor = getattr(request.app.state, "self_health_monitor", None)
    if monitor is None:
        path = os.environ.get(
            "OPENJARVIS_SELF_HEALTH_DB",
            str(Path.home() / ".openjarvis" / "self_health_monitor.sqlite3"),
        )
        monitor = SelfHealthMonitor(path)
        request.app.state.self_health_monitor = monitor
    return monitor


@router.post("/check")
def run_health_check(request: Request):
    """Collect and save one explicit host/process health snapshot."""
    item = _monitor(request).run_check(
        engine=getattr(request.app.state, "engine", None)
    )
    return {"item": item}


@router.get("/current")
def current_health(request: Request):
    """Return the most recently saved health snapshot without probing again."""
    item = _monitor(request).latest()
    if item is None:
        raise HTTPException(
            status_code=404, detail="No health check has been recorded"
        )
    return {"item": item}


@router.get("/checks")
def list_health_checks(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
):
    items = _monitor(request).list_checks(limit=limit)
    return {"items": items, "count": len(items)}


@router.get("/checks/{check_id}")
def get_health_check(check_id: str, request: Request):
    item = _monitor(request).get_check(check_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Health check not found")
    return {"item": item}


@router.delete("/history")
def clear_health_history(request: Request):
    deleted = _monitor(request).clear_history()
    return {"deleted": deleted}
