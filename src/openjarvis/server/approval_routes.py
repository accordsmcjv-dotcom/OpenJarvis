"""REST endpoints for the proactive-agent approval queue."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from openjarvis.tools.approval_store import (
    STATUS_APPROVED,
    STATUS_DENIED,
    ApprovalStore,
    PendingAction,
)

try:
    from fastapi import APIRouter, HTTPException
except ImportError:
    raise ImportError("fastapi is required for approval routes")

logger = logging.getLogger(__name__)

router = APIRouter()

# Singleton that shares the same DB file as ProactiveAgent (WAL mode is safe)
_store: Optional[ApprovalStore] = None


def _get_store() -> ApprovalStore:
    global _store
    if _store is None:
        _store = ApprovalStore()
    return _store


def _serialize(action: PendingAction) -> Dict[str, Any]:
    return {
        "id": action.id,
        "action_type": action.action_type,
        "description": action.description,
        "payload": action.payload,
        "permission_key": action.permission_key,
        "tier": action.tier,
        "status": action.status,
        "created_at": action.created_at,
        "expires_at": action.expires_at,
    }


@router.get("/v1/approvals/pending")
async def list_pending_approvals() -> Dict[str, Any]:
    store = _get_store()
    store.expire_stale()
    actions = store.list_pending()
    return {"actions": [_serialize(a) for a in actions], "count": len(actions)}


def _resolve_action(action_id: str, status: str) -> Dict[str, Any]:
    store = _get_store()
    store.expire_stale()
    action = store.get_action(action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found")
    if action.status == "expired":
        raise HTTPException(status_code=410, detail="Action expired")
    if action.status != "pending":
        raise HTTPException(status_code=409, detail="Action already resolved")
    if not store.resolve_pending_action(action_id, status):
        store.expire_stale()
        latest = store.get_action(action_id)
        if latest is not None and latest.status == "expired":
            raise HTTPException(status_code=410, detail="Action expired")
        raise HTTPException(status_code=409, detail="Action already resolved")
    logger.info("Action %s resolved as %s via UI", action_id, status)
    return {"status": status, "id": action_id}


@router.post("/v1/approvals/{action_id}/approve")
async def approve_action(action_id: str) -> Dict[str, Any]:
    return _resolve_action(action_id, STATUS_APPROVED)


@router.post("/v1/approvals/{action_id}/deny")
async def deny_action(action_id: str) -> Dict[str, Any]:
    return _resolve_action(action_id, STATUS_DENIED)


__all__ = ["router"]
