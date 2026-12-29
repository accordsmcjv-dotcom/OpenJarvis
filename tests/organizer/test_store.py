"""Tests for persistent work organization and automatic daily planning."""

from __future__ import annotations

from datetime import date

import pytest

from openjarvis.organizer.store import WorkOrganizerError, WorkOrganizerStore


@pytest.fixture
def store(tmp_path):
    instance = WorkOrganizerStore(tmp_path / "organizer.db")
    yield instance
    instance.close()


def test_create_update_filter_and_delete(store):
    item = store.create(
        {
            "title": "  Prepare proposal  ",
            "priority": "high",
            "estimate_minutes": 45,
            "tags": ["client", "client", " urgent "],
            "project": "Acme",
        }
    )
    assert item["title"] == "Prepare proposal"
    assert item["tags"] == ["client", "urgent"]
    assert store.list_items(project="Acme")[0]["id"] == item["id"]

    updated = store.update(item["id"], {"status": "done", "description": "Ready"})
    assert updated["status"] == "done"
    assert updated["description"] == "Ready"
    assert store.list_items(include_completed=False) == []
    assert store.delete(item["id"]) is True
    assert store.delete(item["id"]) is False


def test_persistence_across_store_instances(tmp_path):
    path = tmp_path / "persistent.db"
    first = WorkOrganizerStore(path)
    item = first.create({"title": "Persist this task"})
    first.close()

    second = WorkOrganizerStore(path)
    try:
        assert second.get(item["id"])["title"] == "Persist this task"
    finally:
        second.close()


@pytest.mark.parametrize(
    "payload",
    [
        {"title": " "},
        {"title": "Invalid priority", "priority": "critical"},
        {"title": "Invalid status", "status": "waiting"},
        {"title": "Too short", "estimate_minutes": 2},
        {"title": "Bad date", "due_at": "next Tuesday"},
        {"title": "Unknown", "unexpected": True},
    ],
)
def test_rejects_invalid_work_items(store, payload):
    with pytest.raises(WorkOrganizerError):
        store.create(payload)


def test_plan_prioritizes_urgent_and_due_work(store):
    low = store.create(
        {
            "title": "Low priority",
            "priority": "low",
            "estimate_minutes": 30,
        }
    )
    urgent = store.create(
        {
            "title": "Urgent deadline",
            "priority": "urgent",
            "due_at": f"{date.today().isoformat()}T12:00:00",
            "estimate_minutes": 60,
        }
    )
    plan = store.plan_day(
        date.today().isoformat(), start_hour=9, end_hour=12, break_minutes=0, apply=True
    )

    assert [entry["id"] for entry in plan["scheduled"]] == [urgent["id"], low["id"]]
    assert plan["scheduled"][0]["start"].split("T", 1)[1].startswith("09:00")
    assert plan["scheduled"][0]["end"].split("T", 1)[1].startswith("10:00")
    assert store.get(urgent["id"])["scheduled_start"] == plan["scheduled"][0]["start"]


def test_plan_defers_items_that_do_not_fit(store):
    first = store.create(
        {"title": "Long task", "priority": "urgent", "estimate_minutes": 60}
    )
    second = store.create(
        {"title": "Short task", "priority": "low", "estimate_minutes": 30}
    )
    plan = store.plan_day(
        date.today().isoformat(), start_hour=9, end_hour=10, break_minutes=0
    )

    assert [entry["id"] for entry in plan["scheduled"]] == [first["id"]]
    assert [entry["id"] for entry in plan["deferred"]] == [second["id"]]


def test_plan_rejects_invalid_working_window(store):
    with pytest.raises(WorkOrganizerError):
        store.plan_day(date.today().isoformat(), start_hour=17, end_hour=9)


def test_plan_supports_midnight_as_end_of_working_window(store):
    item = store.create({"title": "Evening task", "estimate_minutes": 60})
    plan = store.plan_day(
        date.today().isoformat(), start_hour=23, end_hour=24, break_minutes=0
    )
    assert plan["scheduled"][0]["id"] == item["id"]
    assert (
        plan["working_window"]["end"].endswith("T00:00:00+05:30")
        or "T00:00:00" in plan["working_window"]["end"]
    )


def test_rejects_oversized_fields_and_tag_sets(store):
    with pytest.raises(WorkOrganizerError, match="240"):
        store.create({"title": "x" * 241})
    with pytest.raises(WorkOrganizerError, match="10000"):
        store.create({"title": "Description", "description": "x" * 10001})
    with pytest.raises(WorkOrganizerError, match="30 labels"):
        store.create(
            {"title": "Too many tags", "tags": [f"tag-{i}" for i in range(31)]}
        )


def test_plan_preview_does_not_persist_until_applied(store):
    item = store.create({"title": "Preview only"})
    preview = store.plan_day(date.today().isoformat(), start_hour=9, end_hour=10)
    assert preview["applied"] is False
    assert preview["scheduled"][0]["id"] == item["id"]
    assert store.get(item["id"])["scheduled_start"] is None
