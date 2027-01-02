"""REST API for the Automatic Work Organizer."""

from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from openjarvis.core.paths import get_config_dir
from openjarvis.organizer.store import WorkOrganizerError, WorkOrganizerStore

router = APIRouter(prefix="/v1/work-organizer", tags=["work-organizer"])


class WorkItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=240)
    description: str = Field(default="", max_length=10000)
    status: str = "todo"
    priority: str = "medium"
    due_at: str | None = None
    estimate_minutes: int = Field(default=30, ge=5, le=1440)
    tags: list[str] = Field(default_factory=list, max_length=30)
    project: str = Field(default="", max_length=160)
    scheduled_start: str | None = None


class WorkItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=10000)
    status: str | None = None
    priority: str | None = None
    due_at: str | None = None
    estimate_minutes: int | None = Field(default=None, ge=5, le=1440)
    tags: list[str] | None = Field(default=None, max_length=30)
    project: str | None = Field(default=None, max_length=160)
    scheduled_start: str | None = None


class DayPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: str
    start_hour: int = Field(default=9, ge=0, le=23)
    end_hour: int = Field(default=17, ge=1, le=24)
    break_minutes: int = Field(default=15, ge=0, le=120)
    apply: bool = False


def _store(request: Request) -> WorkOrganizerStore:
    store = getattr(request.app.state, "work_organizer_store", None)
    if store is None:
        path = os.environ.get(
            "OPENJARVIS_WORK_ORGANIZER_DB",
            str(get_config_dir() / "work-organizer.db"),
        )
        store = WorkOrganizerStore(path)
        request.app.state.work_organizer_store = store
    return store


def _translate_error(exc: WorkOrganizerError) -> HTTPException:
    return HTTPException(status_code=422, detail=str(exc))


@router.get("/tasks")
async def list_work_items(
    request: Request,
    status: str | None = None,
    project: str | None = None,
    include_completed: bool = True,
):
    """List tasks, optionally filtered by status or project."""
    try:
        items = _store(request).list_items(
            status=status, project=project, include_completed=include_completed
        )
        return {"items": items, "count": len(items)}
    except WorkOrganizerError as exc:
        raise _translate_error(exc) from exc


@router.post("/tasks", status_code=201)
async def create_work_item(payload: WorkItemCreate, request: Request):
    """Create a work item."""
    try:
        return _store(request).create(payload.model_dump())
    except WorkOrganizerError as exc:
        raise _translate_error(exc) from exc


@router.get("/tasks/{item_id}")
async def get_work_item(item_id: str, request: Request):
    """Fetch one work item."""
    item = _store(request).get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Work item not found")
    return item


@router.patch("/tasks/{item_id}")
async def update_work_item(item_id: str, payload: WorkItemUpdate, request: Request):
    """Update selected work-item fields."""
    try:
        item = _store(request).update(item_id, payload.model_dump(exclude_unset=True))
    except WorkOrganizerError as exc:
        raise _translate_error(exc) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Work item not found")
    return item


@router.delete("/tasks/{item_id}", status_code=204)
async def delete_work_item(item_id: str, request: Request):
    """Delete a work item."""
    if not _store(request).delete(item_id):
        raise HTTPException(status_code=404, detail="Work item not found")
    return None


@router.post("/plan")
async def plan_work_day(payload: DayPlanRequest, request: Request):
    """Automatically prioritize and schedule eligible work for one day."""
    try:
        return _store(request).plan_day(
            payload.day,
            start_hour=payload.start_hour,
            end_hour=payload.end_hour,
            break_minutes=payload.break_minutes,
            apply=payload.apply,
        )
    except WorkOrganizerError as exc:
        raise _translate_error(exc) from exc


__all__ = ["router"]
