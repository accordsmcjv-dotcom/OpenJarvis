"""Explicit approval gate for side-effecting managed-agent tool calls."""

from __future__ import annotations

import logging
import time
from typing import Any

from openjarvis.tools.approval_store import (
    STATUS_APPROVED,
    STATUS_DENIED,
    STATUS_EXPIRED,
    TIER_HIGH,
    ApprovalStore,
)

logger = logging.getLogger(__name__)


def request_tool_approval(
    prompt: str,
    agent_id: str,
    *,
    timeout_seconds: float = 120.0,
    poll_interval: float = 0.5,
    store: Any = None,
) -> bool:
    """Queue a one-shot approval and wait; fail closed on every error/timeout.

    Approval is never remembered: each sensitive tool invocation needs a
    separate decision. The approval UI/API resolves the same SQLite queue.
    """
    if not isinstance(prompt, str) or not prompt.strip() or not agent_id:
        return False

    owns_store = store is None
    approval_store = store or ApprovalStore()
    action = None
    try:
        action = approval_store.queue_action(
            action_type="tool_execution",
            description=prompt[:1200],
            payload={"agent_id": agent_id, "prompt": prompt[:4000]},
            permission_key=f"tool_execution:{agent_id}",
            tier=TIER_HIGH,
            ttl_hours=1,
        )
        deadline = time.monotonic() + max(0.0, float(timeout_seconds))
        while True:
            approval_store.expire_stale()
            current = approval_store.get_action(action.id)
            if current is None:
                return False
            if current.status == STATUS_APPROVED:
                return True
            if current.status in {STATUS_DENIED, STATUS_EXPIRED}:
                return False

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                # Compare-and-set means a concurrent approval wins only if it
                # was committed before this timeout resolution.
                approval_store.resolve_pending_action(action.id, STATUS_EXPIRED)
                current = approval_store.get_action(action.id)
                return bool(current and current.status == STATUS_APPROVED)
            time.sleep(min(max(0.01, poll_interval), remaining))
    except Exception:
        logger.exception("Tool approval request failed; denying execution")
        return False
    finally:
        if owns_store:
            try:
                approval_store.close()
            except Exception:
                logger.debug("Could not close tool approval store", exc_info=True)


__all__ = ["request_tool_approval"]
