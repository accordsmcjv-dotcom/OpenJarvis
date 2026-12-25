"""Workspace assist API routes."""  # noqa: E501

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(tags=["workspace-assist"])


class QuickCaptureRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    content: str = Field(default="", max_length=12000)
    category: str = Field(default="note", max_length=24)


class DismissNotificationRequest(BaseModel):
    notification_id: str = Field(min_length=1, max_length=240)


class SmartReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=6000)
    language: str = Field(default="auto", max_length=12)


@router.get("/notifications")
def context_notifications(limit: int = 30):
    from openjarvis.tools.workspace_assist import build_context_notifications

    try:
        items = build_context_notifications(limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items), "delivery": "in_app"}


@router.post("/notifications/dismiss")
def dismiss_context_notification(body: DismissNotificationRequest):
    from openjarvis.tools.workspace_assist import get_workspace_assist_store

    try:
        get_workspace_assist_store().dismiss_notification(body.notification_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "dismissed", "notification_id": body.notification_id}


@router.get("/quick-captures")
def list_quick_captures(limit: int = 50, query: str = ""):
    from openjarvis.tools.workspace_assist import get_workspace_assist_store

    try:
        items = get_workspace_assist_store().list_captures(limit, query)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("/quick-captures")
def create_quick_capture(body: QuickCaptureRequest):
    from openjarvis.tools.workspace_assist import get_workspace_assist_store

    try:
        item = get_workspace_assist_store().create_capture(**body.model_dump())
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.put("/quick-captures/{capture_id}")
def update_quick_capture(capture_id: str, body: QuickCaptureRequest):
    from openjarvis.tools.workspace_assist import get_workspace_assist_store

    try:
        item = get_workspace_assist_store().update_capture(
            capture_id, **body.model_dump()
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Quick capture not found")
    return {"item": item}


@router.delete("/quick-captures/{capture_id}")
def delete_quick_capture(capture_id: str):
    from openjarvis.tools.workspace_assist import get_workspace_assist_store

    if not get_workspace_assist_store().delete_capture(capture_id):
        raise HTTPException(status_code=404, detail="Quick capture not found")
    return {"status": "deleted", "capture_id": capture_id}


@router.post("/smart-replies")
def smart_replies(body: SmartReplyRequest):
    from openjarvis.tools.workspace_assist import generate_smart_replies

    try:
        items = generate_smart_replies(body.message, body.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items), "sent": False}
