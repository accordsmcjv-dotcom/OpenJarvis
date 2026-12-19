"""HTTP contract tests for the independent mission planner API."""

import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from openjarvis.server.mission_planner_routes import router  # noqa: E402


def test_mission_planner_api_contract(monkeypatch, tmp_path):
    from openjarvis.mission_planner import store as store_module

    instance = store_module.MissionPlannerStore(str(tmp_path / "api.db"))
    monkeypatch.setattr(store_module, "_default_store", instance)
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    created = client.post(
        "/v1/mission-planner/missions",
        json={
            "title": "Release",
            "objective": "Ship safely",
            "steps": [{"title": "Plan"}, {"title": "Test"}],
        },
    )
    assert created.status_code == 200
    mission = created.json()["item"]
    mission_id = mission["id"]
    first, second = mission["steps"]

    next_step = client.get(
        f"/v1/mission-planner/missions/{mission_id}/next-step"
    ).json()["item"]
    assert next_step["id"] == first["id"]
    blocked = client.patch(
        f"/v1/mission-planner/missions/{mission_id}/steps/{second['id']}",
        json={"status": "in_progress"},
    )
    assert blocked.status_code == 400

    assert (
        client.patch(
            f"/v1/mission-planner/missions/{mission_id}/steps/{first['id']}",
            json={"status": "in_progress"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/v1/mission-planner/missions/{mission_id}/steps/{first['id']}",
            json={"status": "completed", "result": "passed"},
        ).status_code
        == 200
    )
    assert client.get(f"/v1/mission-planner/missions/{mission_id}").status_code == 200
    deleted = client.delete(f"/v1/mission-planner/missions/{mission_id}")
    assert deleted.status_code == 200
    assert client.get(f"/v1/mission-planner/missions/{mission_id}").status_code == 404
    instance.close()


def test_invalid_mission_payload_returns_422():
    app = FastAPI()
    app.include_router(router)
    response = TestClient(app).post(
        "/v1/mission-planner/missions",
        json={"title": "No steps", "steps": []},
    )
    assert response.status_code == 422
