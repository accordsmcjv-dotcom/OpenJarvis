"""API routes for user-managed long-term memories."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/long-term-memory", tags=["long-term-memory"])


class LongTermMemoryRequest(BaseModel):
    title: str
    content: str
    category: str = "general"
    tags: list[str] = Field(default_factory=list)
    importance: int = 3
    pinned: bool = False
    memory_id: str = ""


@router.get("")
def list_long_term_memories(category: str = "", limit: int = 100):
    from openjarvis.tools.long_term_memory import get_long_term_memory_store

    try:
        items = get_long_term_memory_store().list_memories(category, limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("")
def save_long_term_memory(body: LongTermMemoryRequest):
    from openjarvis.tools.long_term_memory import get_long_term_memory_store

    try:
        item = get_long_term_memory_store().save(
            title=body.title,
            content=body.content,
            category=body.category,
            tags=body.tags,
            importance=body.importance,
            pinned=body.pinned,
            memory_id=body.memory_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.delete("/{memory_id}")
def delete_long_term_memory(memory_id: str):
    from openjarvis.tools.long_term_memory import get_long_term_memory_store

    if not get_long_term_memory_store().delete(memory_id):
        raise HTTPException(status_code=404, detail="Long-term memory not found")
    return {"status": "deleted", "memory_id": memory_id}
