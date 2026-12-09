"""Independent API for multi-step mission planning."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/mission-planner", tags=["mission-planner"])


class MissionStepInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=4000)


class MissionCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    objective: str = Field(default="", max_length=4000)
    steps: list[MissionStepInput] = Field(min_length=1, max_length=50)


class MissionStepUpdateRequest(BaseModel):
    status: str
    result: str = Field(default="", max_length=8000)


class MissionStatusRequest(BaseModel):
    status: str


def _store():
    from openjarvis.mission_planner.store import get_mission_planner_store

    return get_mission_planner_store()


@router.get("/missions")
def list_missions(status: str = "", limit: int = 50):
    try:
        items = _store().list_missions(status=status, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("/missions")
def create_mission(body: MissionCreateRequest):
    try:
        item = _store().create_mission(
            body.title, body.objective, [step.model_dump() for step in body.steps]
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.get("/missions/{mission_id}")
def get_mission(mission_id: str):
    item = _store().get_mission(mission_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Mission not found")
    return {"item": item}


@router.get("/missions/{mission_id}/next-step")
def get_next_mission_step(mission_id: str):
    store = _store()
    if store.get_mission(mission_id) is None:
        raise HTTPException(status_code=404, detail="Mission not found")
    return {"item": store.next_step(mission_id)}


@router.patch("/missions/{mission_id}/steps/{step_id}")
def update_mission_step(mission_id: str, step_id: str, body: MissionStepUpdateRequest):
    try:
        item = _store().update_step(mission_id, step_id, body.status, body.result)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.patch("/missions/{mission_id}/status")
def update_mission_status(mission_id: str, body: MissionStatusRequest):
    try:
        item = _store().set_mission_status(mission_id, body.status)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.delete("/missions/{mission_id}")
def delete_mission(mission_id: str):
    if not _store().delete_mission(mission_id):
        raise HTTPException(status_code=404, detail="Mission not found")
    return {"status": "deleted", "mission_id": mission_id}
