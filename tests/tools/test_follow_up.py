"""Tests for persistent Smart Follow-up reminders and tools."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from openjarvis.tools.follow_up import (
    CompleteFollowUpTool,
    CreateFollowUpTool,
    FollowUpStore,
    ListFollowUpsTool,
    SnoozeFollowUpTool,
)


@pytest.fixture
def store(tmp_path):
    instance = FollowUpStore(str(tmp_path / "follow-ups.db"))
    yield instance
    instance.close()


def test_follow_up_persists_and_normalizes_timezone(store):
    due = datetime(
        2026,
        12,
        8,
        10,
        0,
        tzinfo=timezone(timedelta(hours=5, minutes=30)),
    )
    item = store.create(
        "Call the supplier",
        due.isoformat(),
        context="Waiting for quote",
        source="Supplier",
    )
    assert item["status"] == "active"
    assert item["due_at"] == "2026-12-08T04:30:00+00:00"
    assert store.list()[0]["id"] == item["id"]


def test_follow_up_rejects_missing_or_naive_due_datetime(store):
    with pytest.raises(ValueError, match="timezone"):
        store.create("Call back", "2026-12-08T10:00:00")
    with pytest.raises(ValueError, match="required"):
        store.create("  ", "2026-12-08T10:00:00+05:30")


def test_due_filter_and_status_filter(store):
    now = datetime.now(timezone.utc)
    due = store.create("Due now", now.isoformat())
    store.create("Later", (now + timedelta(days=1)).isoformat())
    due_items = store.list(due_before=now.isoformat())
    assert [item["id"] for item in due_items] == [due["id"]]
    assert store.list(status="completed") == []
    assert len(store.list(status="all")) == 2


def test_complete_is_idempotent_and_only_completes_active(store):
    item = store.create("Send proposal", datetime.now(timezone.utc).isoformat())
    assert store.complete(item["id"]) is True
    assert store.complete(item["id"]) is False
    completed = store.list(status="completed")
    assert completed[0]["status"] == "completed"
    assert completed[0]["completed_at"]


def test_create_tool_returns_persistent_follow_up(store):
    tool = CreateFollowUpTool(store)
    result = tool.execute(title="Reply to customer", due_at="2026-12-08T10:00:00+05:30")
    assert result.success is True
    assert json.loads(result.content)["title"] == "Reply to customer"


def test_list_and_complete_tools(store):
    item = store.create("Review document", "2026-12-08T10:00:00+05:30")
    listed = ListFollowUpsTool(store).execute(status="active")
    assert json.loads(listed.content)[0]["id"] == item["id"]
    completed = CompleteFollowUpTool(store).execute(follow_up_id=item["id"])
    assert completed.success is True
    assert CompleteFollowUpTool(store).execute(follow_up_id=item["id"]).success is False


def test_tools_reject_invalid_input(store):
    assert CreateFollowUpTool(store).execute(title="No due date").success is False
    assert ListFollowUpsTool(store).execute(status="unknown").success is False
    assert CompleteFollowUpTool(store).execute().success is False


def test_update_and_delete_follow_up(store):
    item = store.create(
        "Call supplier", "2026-12-08T10:00:00+05:30", context="Quote", source="Vendor"
    )
    updated = store.update(
        item["id"],
        "Call supplier again",
        "2026-12-09T11:00:00+05:30",
        context="Revised quote",
        source="Vendor",
    )
    assert updated is not None
    assert updated["title"] == "Call supplier again"
    assert updated["context"] == "Revised quote"
    assert store.delete(item["id"]) is True
    assert store.delete(item["id"]) is False


def test_completed_follow_up_cannot_be_edited_or_deleted(store):
    item = store.create("Close task", "2026-12-08T10:00:00+05:30")
    assert store.complete(item["id"]) is True
    assert (
        store.update(item["id"], "Change completed task", "2026-12-09T10:00:00+05:30")
        is None
    )
    assert store.delete(item["id"]) is False
    completed = store.list(status="completed")
    assert len(completed) == 1
    assert completed[0]["id"] == item["id"]


def test_snooze_moves_active_follow_up_and_requires_approval(store):
    item = store.create("Call back", datetime.now(timezone.utc).isoformat())
    before = datetime.now(timezone.utc)
    assert store.snooze(item["id"], 10) is True
    due = datetime.fromisoformat(store.list()[0]["due_at"])
    latest = datetime.now(timezone.utc) + timedelta(minutes=10, seconds=2)
    assert before + timedelta(minutes=10) <= due <= latest
    assert SnoozeFollowUpTool(store).spec.requires_confirmation is True


def test_snooze_rejects_invalid_intervals_and_completed_items(store):
    item = store.create("Review quote", datetime.now(timezone.utc).isoformat())
    with pytest.raises(ValueError, match="5, 10, or 15"):
        store.snooze(item["id"], 20)
    assert store.complete(item["id"]) is True
    assert store.snooze(item["id"], 5) is False


def test_snooze_tool_rejects_invalid_requests(store):
    tool = SnoozeFollowUpTool(store)
    assert not tool.execute(follow_up_id="", minutes=5).success
    assert not tool.execute(follow_up_id="missing", minutes=True).success
    assert not tool.execute(follow_up_id="missing", minutes=20).success
