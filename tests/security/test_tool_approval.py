"""Tests for the managed-agent tool approval lifecycle."""

from __future__ import annotations

from openjarvis.security.tool_approval import request_tool_approval
from openjarvis.tools.approval_store import (
    STATUS_APPROVED,
    STATUS_DENIED,
    STATUS_EXPIRED,
    ApprovalStore,
)


def test_tool_approval_waits_for_explicit_approval(tmp_path, monkeypatch):
    store = ApprovalStore(db_path=str(tmp_path / "approval.db"))

    def approve_on_poll(_seconds):
        pending = store.list_pending()
        assert len(pending) == 1
        assert pending[0].action_type == "tool_execution"
        assert pending[0].tier == "high"
        assert store.resolve_pending_action(pending[0].id, STATUS_APPROVED)

    monkeypatch.setattr("openjarvis.security.tool_approval.time.sleep", approve_on_poll)
    try:
        assert request_tool_approval(
            "Allow file write?",
            "agent-1",
            timeout_seconds=1,
            poll_interval=0.01,
            store=store,
        )
        assert store.list_pending() == []
    finally:
        store.close()


def test_tool_approval_denial_blocks_execution(tmp_path, monkeypatch):
    store = ApprovalStore(db_path=str(tmp_path / "approval.db"))

    def deny_on_poll(_seconds):
        pending = store.list_pending()
        assert len(pending) == 1
        assert store.resolve_pending_action(pending[0].id, STATUS_DENIED)

    monkeypatch.setattr("openjarvis.security.tool_approval.time.sleep", deny_on_poll)
    try:
        assert not request_tool_approval(
            "Allow channel send?",
            "agent-1",
            timeout_seconds=1,
            poll_interval=0.01,
            store=store,
        )
        assert store.list_pending() == []
    finally:
        store.close()


def test_tool_approval_timeout_expires_request(tmp_path):
    store = ApprovalStore(db_path=str(tmp_path / "approval.db"))
    try:
        assert not request_tool_approval(
            "Allow delete?",
            "agent-1",
            timeout_seconds=0,
            poll_interval=0.01,
            store=store,
        )
        actions = store._conn.execute("SELECT status FROM pending_actions").fetchall()
        assert actions == [(STATUS_EXPIRED,)]
    finally:
        store.close()


def test_approval_payload_keeps_context_for_user(tmp_path, monkeypatch):
    store = ApprovalStore(db_path=str(tmp_path / "approval.db"))

    def deny_on_poll(_seconds):
        pending = store.list_pending()
        assert pending[0].payload["agent_id"] == "agent-2"
        assert pending[0].payload["prompt"] == "Send message?"
        store.resolve_pending_action(pending[0].id, STATUS_DENIED)

    monkeypatch.setattr("openjarvis.security.tool_approval.time.sleep", deny_on_poll)
    try:
        assert not request_tool_approval(
            "Send message?",
            "agent-2",
            timeout_seconds=1,
            poll_interval=0.01,
            store=store,
        )
    finally:
        store.close()


def test_expired_request_cannot_be_approved(tmp_path):
    store = ApprovalStore(db_path=str(tmp_path / "expired.db"))
    try:
        action = store.queue_action(
            action_type="tool_execution",
            description="Allow write?",
            payload={},
            permission_key="tool_execution:agent-1",
            tier="high",
        )
        store._conn.execute(
            "UPDATE pending_actions SET expires_at = ? WHERE id = ?",
            ("2000-01-01T00:00:00+00:00", action.id),
        )
        store._conn.commit()
        assert not store.resolve_pending_action(action.id, STATUS_APPROVED)
        store.expire_stale()
        assert store.get_action(action.id).status == STATUS_EXPIRED
    finally:
        store.close()
