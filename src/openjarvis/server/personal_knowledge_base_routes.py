"""Standalone CRUD and search API for the user-owned Personal Knowledge Base."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/v1/personal-knowledge-base", tags=["personal-knowledge-base"]
)


class KnowledgeItemRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    source: str = Field(default="", max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=30)
    item_id: str = ""


@router.get("")
def list_items(limit: int = Query(default=100, ge=1, le=200)):
    from openjarvis.tools.personal_knowledge_base import (
        get_personal_knowledge_base_store,
    )

    try:
        items = get_personal_knowledge_base_store().list_items(limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.get("/search")
def search_items(
    q: str = Query(min_length=1, max_length=300),
    limit: int = Query(default=50, ge=1, le=200),
):
    from openjarvis.tools.personal_knowledge_base import (
        get_personal_knowledge_base_store,
    )

    try:
        items = get_personal_knowledge_base_store().search(q, limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"query": q, "items": items, "count": len(items)}


@router.post("")
def save_item(body: KnowledgeItemRequest):
    from openjarvis.tools.personal_knowledge_base import (
        get_personal_knowledge_base_store,
    )

    try:
        item = get_personal_knowledge_base_store().save(
            title=body.title,
            content=body.content,
            source=body.source,
            tags=body.tags,
            item_id=body.item_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.delete("/{item_id}")
def delete_item(item_id: str):
    from openjarvis.tools.personal_knowledge_base import (
        get_personal_knowledge_base_store,
    )

    if not get_personal_knowledge_base_store().delete(item_id):
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    return {"status": "deleted", "item_id": item_id}
