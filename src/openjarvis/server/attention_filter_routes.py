"""Intelligent Attention Filter API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/attention-filter", tags=["attention-filter"])


class AttentionSettingsRequest(BaseModel):
    vip_keywords: list[str] | None = Field(default=None, max_length=50)
    muted_keywords: list[str] | None = Field(default=None, max_length=50)
    urgent_keywords: list[str] | None = Field(default=None, max_length=50)
    focus_mode: bool | None = None


class ClassifyNotificationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    body: str = Field(default="", max_length=4000)
    sender: str = Field(default="", max_length=180)


@router.get("/settings")
def get_attention_settings():
    from openjarvis.tools.attention_filter import get_attention_filter_store

    return get_attention_filter_store().get_settings()


@router.put("/settings")
def update_attention_settings(body: AttentionSettingsRequest):
    from openjarvis.tools.attention_filter import get_attention_filter_store

    try:
        changes = body.model_dump(exclude_unset=True, exclude_none=True)
        return get_attention_filter_store().update_settings(changes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/classify")
def classify_notification(body: ClassifyNotificationRequest):
    from openjarvis.tools.attention_filter import get_attention_filter_store

    try:
        return get_attention_filter_store().classify(
            body.title, body.body, body.sender
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/notifications")
def filtered_workspace_notifications(limit: int = 30):
    from openjarvis.tools.attention_filter import get_attention_filter_store
    from openjarvis.tools.workspace_assist import build_context_notifications

    try:
        store = get_attention_filter_store()
        items = build_context_notifications(limit)
        result = []
        for item in items:
            classification = store.classify(
                item.get("title", "सूचना"),
                item.get("reason", "") + " " + item.get("context", ""),
            )
            result.append({**item, **classification})
        visible = [item for item in result if item["visible"]]
        return {
            "items": visible,
            "suppressed_count": len(result) - len(visible),
            "count": len(visible),
            "focus_mode": store.get_settings()["focus_mode"],
            "delivery": "in_app_only",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
