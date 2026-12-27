"""API tests for explicit follow-up snooze intervals."""

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.server.api_routes import include_all_routes
from openjarvis.tools.follow_up import FollowUpStore


def test_snooze_route_accepts_only_supported_intervals(tmp_path, monkeypatch):
    store = FollowUpStore(str(tmp_path / "follow-ups.db"))
    monkeypatch.setattr(
        "openjarvis.tools.follow_up.get_follow_up_store",
        lambda: store,
    )
    app = FastAPI()
    include_all_routes(app)
    client = TestClient(app)
    try:
        created = client.post(
            "/v1/follow-ups",
            json={
                "title": "Call supplier",
                "due_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        follow_up_id = created.json()["item"]["id"]
        response = client.post(
            "/v1/follow-ups/snooze",
            json={"follow_up_id": follow_up_id, "minutes": 10},
        )
        assert response.status_code == 200
        due = datetime.fromisoformat(store.list()[0]["due_at"])
        remaining = (due - datetime.now(timezone.utc)).total_seconds()
        assert 10 * 60 - 2 <= remaining <= 10 * 60 + 2

        invalid = client.post(
            "/v1/follow-ups/snooze",
            json={"follow_up_id": follow_up_id, "minutes": 20},
        )
        assert invalid.status_code == 400

        assert store.complete(follow_up_id) is True
        completed = client.post(
            "/v1/follow-ups/snooze",
            json={"follow_up_id": follow_up_id, "minutes": 5},
        )
        assert completed.status_code == 404
    finally:
        store.close()
