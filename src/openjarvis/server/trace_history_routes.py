"""Dedicated Trace History search API over the core trace recorder."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

router = APIRouter(prefix="/v1/traces", tags=["trace-history"])


@router.get("/history")
async def trace_history(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    query: str = Query(default="", max_length=500),
    agent: str | None = None,
    outcome: str | None = None,
):
    """Search/filter the core trace stream for the Trace History feature.

    Trace History intentionally reads the shared trace recorder: it must not
    duplicate raw interaction traces into a second database.
    """
    store = getattr(request.app.state, "trace_store", None)
    if store is None:
        return {"items": [], "count": 0, "total": 0}
    try:
        if query.strip():
            matches = store.search(query.strip(), agent=agent, limit=limit)
            items = [
                {
                    "id": item["trace_id"],
                    "query": item["query"],
                    "result": item["result"],
                    "agent": item["agent"],
                    "model": item["model"],
                    "outcome": item["outcome"],
                    "created_at": item["started_at"],
                }
                for item in matches
            ]
        else:
            traces = store.list_traces(agent=agent, outcome=outcome, limit=limit)
            items = [
                {
                    "id": trace.trace_id,
                    "query": trace.query,
                    "result": trace.result,
                    "agent": trace.agent,
                    "model": trace.model,
                    "outcome": trace.outcome,
                    "created_at": trace.started_at,
                }
                for trace in traces
            ]
        return {"items": items, "count": len(items), "total": store.count()}
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail="Trace history could not be loaded"
        ) from exc
