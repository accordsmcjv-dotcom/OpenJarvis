"""Tests for local-first workspace memory features."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone

import pytest

from openjarvis.tools.workspace_memory import WorkspaceMemoryStore


@pytest.fixture
def store(tmp_path):
    instance = WorkspaceMemoryStore(str(tmp_path / "workspace.db"))
    yield instance
    instance.close()


def test_drawing_save_list_get_and_delete(store):
    image = "data:image/png;base64," + base64.b64encode(b"small-png").decode()
    saved = store.save_drawing("Floor plan", "Entrance and two rooms", image)
    assert saved["title"] == "Floor plan"
    assert store.list_drawings()[0]["id"] == saved["id"]
    assert store.get_drawing(saved["id"])["image_data"] == image
    assert store.delete_drawing(saved["id"]) is True
    assert store.get_drawing(saved["id"]) is None


@pytest.mark.parametrize(
    ("title", "image", "message"),
    [
        (" ", "data:image/png;base64,eA==", "title is required"),
        ("Sketch", "data:text/plain;base64,eA==", "data URL"),
        ("Sketch", "data:image/png;base64,@@@", "invalid"),
    ],
)
def test_drawing_rejects_invalid_input(store, title, image, message):
    with pytest.raises(ValueError, match=message):
        store.save_drawing(title, "", image)


def test_site_visit_persists_contact_notes_and_coordinates(store):
    visit = store.create_site_visit(
        "Badnera Warehouse",
        "2026-12-08T09:00:00+05:30",
        contact="Site manager",
        phone="+919876543210",
        address="Badnera",
        notes="Check roof leakage",
        next_action="Send estimate",
        follow_up_at="2026-12-09T10:00:00+05:30",
        latitude=20.87,
        longitude=77.73,
    )
    stored = store.list_site_visits()[0]
    assert stored["id"] == visit["id"]
    assert stored["site_name"] == "Badnera Warehouse"
    assert stored["latitude"] == 20.87
    assert stored["follow_up_at"] == "2026-12-09T04:30:00+00:00"


def test_site_visit_requires_timezone_and_coordinate_pair(store):
    with pytest.raises(ValueError, match="timezone"):
        store.create_site_visit("Site", "2026-12-08T09:00:00")
    with pytest.raises(ValueError, match="supplied together"):
        store.create_site_visit(
            "Site", "2026-12-08T09:00:00+05:30", latitude=20.0
        )
    with pytest.raises(ValueError, match="out of range"):
        store.create_site_visit(
            "Site", "2026-12-08T09:00:00+05:30", latitude=100, longitude=200
        )


def test_priority_score_ranks_overdue_high_importance_first(store):
    overdue = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
    low = store.create_priority(
        "Routine review", due_at=future, importance=1, urgency=1
    )
    high = store.create_priority(
        "Urgent customer issue", due_at=overdue, importance=5, urgency=5
    )
    items = store.list_priorities()
    assert items[0]["id"] == high["id"]
    assert items[0]["score"] > low["score"]


def test_priority_validation_and_completion(store):
    with pytest.raises(ValueError, match="importance"):
        store.create_priority("Task", importance=6)
    item = store.create_priority("Prepare quotation")
    assert store.complete_priority(item["id"]) is True
    assert store.complete_priority(item["id"]) is False
    assert store.list_priorities(status="completed")[0]["status"] == "completed"
