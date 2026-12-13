"""API routes for Group 3 memory search, adaptive learning, and knowledge base."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/intelligence-memory", tags=["intelligence-memory"])


class KnowledgeRequest(BaseModel):
    title: str
    content: str
    category: str = "general"
    tags: list[str] = Field(default_factory=list)
    item_id: str = ""


class FeedbackRequest(BaseModel):
    skill: str
    outcome: str
    rating: int
    note: str = ""


@router.get("/search")
def memory_search(q: str = Query(min_length=1, max_length=300), limit: int = 50):
    from openjarvis.tools.intelligence_memory import get_intelligence_memory_store
    from openjarvis.tools.long_term_memory import get_long_term_memory_store

    try:
        query = q.strip().casefold()
        docs = get_intelligence_memory_store().search(query, limit)
        memories = []
        terms = [term for term in query.split() if len(term) > 1]
        for item in get_long_term_memory_store().list_memories(limit=200):
            searchable = " ".join(
                (
                    item["title"],
                    item["content"],
                    item["category"],
                    " ".join(item["tags"]),
                )
            ).casefold()
            score = sum(searchable.count(term) for term in terms)
            if score:
                item["kind"] = "long-term-memory"
                item["score"] = score
                memories.append(item)
        ranked = sorted(
            docs + memories,
            key=lambda item: (
                item["score"],
                item.get("updated_at", ""),
            ),
            reverse=True,
        )
        return {"query": q, "items": ranked[:limit]}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/knowledge")
def list_knowledge(limit: int = 100):
    from openjarvis.tools.intelligence_memory import get_intelligence_memory_store

    try:
        items = get_intelligence_memory_store().list_knowledge(limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items, "count": len(items)}


@router.post("/knowledge")
def save_knowledge(body: KnowledgeRequest):
    from openjarvis.tools.intelligence_memory import get_intelligence_memory_store

    try:
        item = get_intelligence_memory_store().save_knowledge(
            body.title,
            body.content,
            body.category,
            body.tags,
            body.item_id,
        )
        return {"item": item}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/knowledge/{item_id}")
def delete_knowledge(item_id: str):
    from openjarvis.tools.intelligence_memory import get_intelligence_memory_store

    deleted = get_intelligence_memory_store().delete_knowledge(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    return {"status": "deleted", "item_id": item_id}


@router.post("/feedback")
def record_learning_feedback(body: FeedbackRequest):
    from openjarvis.tools.intelligence_memory import get_intelligence_memory_store

    try:
        item = get_intelligence_memory_store().record_feedback(
            body.skill,
            body.outcome,
            body.rating,
            body.note,
        )
        return {"item": item}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/learning-summary")
def adaptive_learning_summary():
    from openjarvis.tools.intelligence_memory import get_intelligence_memory_store

    skills = get_intelligence_memory_store().learning_summary()
    return {"skills": skills}
