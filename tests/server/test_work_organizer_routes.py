"""HTTP tests for the Automatic Work Organizer routes."""

from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.work_organizer_routes import router


def test_work_organizer_api_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "OPENJARVIS_WORK_ORGANIZER_DB", str(tmp_path / "work-organizer.db")
    )
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    created = client.post(
        "/v1/work-organizer/tasks",
        json={
            "title": "Prepare launch checklist",
            "priority": "high",
            "estimate_minutes": 40,
            "tags": ["release"],
        },
    )
    assert created.status_code == 201
    item_id = created.json()["id"]

    listed = client.get("/v1/work-organizer/tasks?include_completed=false")
    assert listed.status_code == 200
    assert listed.json()["count"] == 1

    planned = client.post(
        "/v1/work-organizer/plan",
        json={
            "day": date.today().isoformat(),
            "start_hour": 9,
            "end_hour": 10,
            "apply": True,
        },
    )
    assert planned.status_code == 200
    assert planned.json()["scheduled"][0]["id"] == item_id

    updated = client.patch(
        f"/v1/work-organizer/tasks/{item_id}", json={"status": "done"}
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"

    deleted = client.delete(f"/v1/work-organizer/tasks/{item_id}")
    assert deleted.status_code == 204
    assert client.get(f"/v1/work-organizer/tasks/{item_id}").status_code == 404


def test_work_organizer_api_validation(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "OPENJARVIS_WORK_ORGANIZER_DB", str(tmp_path / "work-organizer.db")
    )
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    response = client.post(
        "/v1/work-organizer/tasks",
        json={"title": "Bad priority", "priority": "immediate"},
    )
    assert response.status_code == 422


def test_main_api_registers_work_organizer_routes():
    from openjarvis.server.api_routes import include_all_routes

    app = FastAPI()
    include_all_routes(app)
    paths = [route.path for route in app.routes]
    assert "/v1/work-organizer/tasks" in paths
    assert "/v1/work-organizer/plan" in paths


def test_plan_preview_does_not_change_task_schedule(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "OPENJARVIS_WORK_ORGANIZER_DB", str(tmp_path / "preview.db")
    )
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    created = client.post("/v1/work-organizer/tasks", json={"title": "Preview task"})
    item_id = created.json()["id"]

    preview = client.post(
        "/v1/work-organizer/plan",
        json={"day": date.today().isoformat(), "start_hour": 9, "end_hour": 10},
    )
    assert preview.status_code == 200
    assert preview.json()["applied"] is False
    item = client.get(f"/v1/work-organizer/tasks/{item_id}").json()
    assert item["scheduled_start"] is None
