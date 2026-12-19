"""Tests for the independent multi-step mission planner store."""

import pytest

from openjarvis.mission_planner.store import MissionPlannerStore


@pytest.fixture
def store(tmp_path):
    instance = MissionPlannerStore(str(tmp_path / "missions.db"))
    yield instance
    instance.close()


def _mission(store):
    return store.create_mission(
        "Prepare launch",
        "Complete the launch checklist",
        [{"title": "Research"}, {"title": "Build"}, {"title": "Verify"}],
    )


def test_create_and_list_mission(store):
    mission = _mission(store)
    assert mission["status"] == "active"
    assert [step["position"] for step in mission["steps"]] == [0, 1, 2]
    assert store.list_missions()[0]["id"] == mission["id"]
    assert mission["progress"] == 0


def test_next_step_and_sequential_progression(store):
    mission = _mission(store)
    first, second = mission["steps"][:2]
    assert store.next_step(mission["id"])["id"] == first["id"]
    with pytest.raises(ValueError, match="previous steps"):
        store.update_step(mission["id"], second["id"], "in_progress")
    store.update_step(mission["id"], first["id"], "in_progress")
    store.update_step(mission["id"], first["id"], "completed", "Research done")
    assert store.next_step(mission["id"])["id"] == second["id"]


def test_completion_updates_mission_and_progress(store):
    mission = _mission(store)
    for step in mission["steps"]:
        store.update_step(mission["id"], step["id"], "in_progress")
        updated = store.update_step(mission["id"], step["id"], "completed")
    assert updated["status"] == "completed"
    assert updated["progress"] == 1


def test_failed_step_can_be_retried(store):
    mission = _mission(store)
    step = mission["steps"][0]
    store.update_step(mission["id"], step["id"], "in_progress")
    failed = store.update_step(mission["id"], step["id"], "failed", "temporary error")
    assert failed["status"] == "failed"
    retried = store.update_step(mission["id"], step["id"], "in_progress")
    assert retried["steps"][0]["status"] == "in_progress"


def test_skip_step_and_complete_mission(store):
    mission = _mission(store)
    for step in mission["steps"]:
        store.update_step(mission["id"], step["id"], "skipped")
    updated = store.get_mission(mission["id"])
    assert updated["status"] == "completed"
    assert updated["progress"] == 1


def test_validation_and_missing_records(store):
    with pytest.raises(ValueError):
        store.create_mission("", "", [{"title": "one"}])
    with pytest.raises(ValueError):
        store.create_mission("empty", "", [])
    assert store.get_mission("missing") is None
    assert store.delete_mission("missing") is False


def test_delete_mission(store):
    mission = _mission(store)
    assert store.delete_mission(mission["id"]) is True
    assert store.get_mission(mission["id"]) is None


def test_pause_blocks_step_updates_and_resume_restores_progress(store):
    mission = _mission(store)
    step = mission["steps"][0]
    paused = store.set_mission_status(mission["id"], "paused")
    assert paused["status"] == "paused"
    with pytest.raises(ValueError, match="must be active"):
        store.update_step(mission["id"], step["id"], "in_progress")
    resumed = store.set_mission_status(mission["id"], "active")
    assert resumed["status"] == "active"
    store.update_step(mission["id"], step["id"], "in_progress")


def test_terminal_mission_cannot_be_reopened(store):
    mission = _mission(store)
    for step in mission["steps"]:
        store.update_step(mission["id"], step["id"], "skipped")
    with pytest.raises(ValueError, match="completed or failed"):
        store.set_mission_status(mission["id"], "active")
