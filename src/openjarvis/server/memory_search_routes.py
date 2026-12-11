"""Search user-approved long-term memories without ingesting chat history."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/v1/memory-search", tags=["memory-search"])


def _score_memory(item: dict, terms: list[str]) -> int:
    title = str(item.get("title", "")).casefold()
    content = str(item.get("content", "")).casefold()
    category = str(item.get("category", "")).casefold()
    tags = " ".join(item.get("tags", [])).casefold()
    return (
        sum(title.count(term) * 4 for term in terms)
        + sum(content.count(term) * 2 for term in terms)
        + sum(category.count(term) for term in terms)
        + sum(tags.count(term) * 2 for term in terms)
    )


@router.get("")
def search_memories(
    q: str = Query(min_length=1, max_length=300),
    limit: int = Query(default=20, ge=1, le=100),
):
    """Return ranked matches from explicitly saved local long-term memories."""
    from openjarvis.tools.long_term_memory import get_long_term_memory_store

    query = q.strip().casefold()
    if not query:
        raise HTTPException(status_code=400, detail="query must not be blank")
    terms = [term for term in query.split() if len(term) > 1]
    if not terms:
        raise HTTPException(status_code=400, detail="query must include a term")
    try:
        memories = get_long_term_memory_store().list_memories(limit=200)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    matches = []
    for memory in memories:
        score = _score_memory(memory, terms)
        if score:
            matches.append({**memory, "score": score})
    matches.sort(
        key=lambda item: (
            item["score"],
            bool(item.get("pinned")),
            item.get("importance", 0),
            item.get("updated_at", ""),
        ),
        reverse=True,
    )
    return {"query": q, "items": matches[:limit], "count": min(len(matches), limit)}
