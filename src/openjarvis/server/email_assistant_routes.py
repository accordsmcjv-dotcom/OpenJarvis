"""API routes for the independent Smart Email Assistant feature."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from openjarvis.email_assistant.store import EmailDraftStore


class EmailDraftCreate(BaseModel):
    """Fields required to save a user-authored email draft."""

    recipient: str = Field(default="", max_length=320)
    subject: str = Field(min_length=1, max_length=998)
    body: str = Field(min_length=1, max_length=100_000)
    tone: str = Field(default="professional", max_length=40)
    intent: str = Field(default="", max_length=2_000)


class EmailDraftUpdate(BaseModel):
    """Optional fields to update on an existing draft."""

    model_config = ConfigDict(extra="forbid")

    recipient: str | None = Field(default=None, max_length=320)
    subject: str | None = Field(default=None, min_length=1, max_length=998)
    body: str | None = Field(default=None, min_length=1, max_length=100_000)
    tone: str | None = Field(default=None, max_length=40)
    intent: str | None = Field(default=None, max_length=2_000)


def create_email_assistant_router(*, db_path: str = "") -> APIRouter:
    """Create a router backed by its own email-assistant database."""

    router = APIRouter(
        prefix="/v1/email-assistant/drafts", tags=["smart-email-assistant"]
    )
    store = EmailDraftStore(db_path=db_path)

    @router.get("")
    async def list_drafts(
        q: str = Query(default="", max_length=500),
        limit: int = Query(default=50, ge=1, le=100),
    ):
        return [draft.__dict__ for draft in store.list(query=q, limit=limit)]

    @router.post("", status_code=201)
    async def create_draft(payload: EmailDraftCreate):
        draft = store.create(**payload.model_dump())
        return draft.__dict__

    @router.get("/{draft_id}")
    async def get_draft(draft_id: str):
        draft = store.get(draft_id)
        if draft is None:
            raise HTTPException(status_code=404, detail="Email draft not found")
        return draft.__dict__

    @router.patch("/{draft_id}")
    async def update_draft(draft_id: str, payload: EmailDraftUpdate):
        changes = payload.model_dump(exclude_unset=True, exclude_none=True)
        draft = store.update(draft_id, **changes)
        if draft is None:
            raise HTTPException(status_code=404, detail="Email draft not found")
        return draft.__dict__

    @router.delete("/{draft_id}", status_code=204)
    async def delete_draft(draft_id: str):
        if not store.delete(draft_id):
            raise HTTPException(status_code=404, detail="Email draft not found")
        return None

    return router
