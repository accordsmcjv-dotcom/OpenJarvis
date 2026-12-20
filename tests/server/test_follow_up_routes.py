"""API integration tests for Smart Follow-up reminders and snooze actions."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from openjarvis.server.api_routes import include_all_routes  # noqa: E402
from openjarvis.tools.follow_up import FollowUpStore  # noqa: E402


@pytest.fixture
def client_and_store(tmp_path, monkeypatch):
    import openjarvis.tools.follow_up as follow_up_module

    store = FollowUpStore(str(tmp_path / "follow-ups-api.db"))
    monkeypatch.setattr(follow_up_module, "get_follow_up_store", lambda: store)
    app = FastAPI()
    include_all_routes(app)
    with TestClient(app) as client:
        yield client, store
    store.close()


def test_follow_up_api_create_list_and_complete(client_and_store):
    client, _store = client_and_store
    response = client.post(
        "/v1/follow-ups",
        json={
            "title": "ग्राहकाला फोन करा",
            "due_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert response.status_code == 200
    item = response.json()["item"]
    assert item["title"] == "ग्राहकाला फोन करा"

    listed = client.get("/v1/follow-ups?status=active")
    assert listed.status_code == 200
    assert [entry["id"] for entry in listed.json()["items"]] == [item["id"]]

    completed = client.post(
        "/v1/follow-ups/complete", json={"follow_up_id": item["id"]}
    )
    assert completed.status_code == 200
    assert completed.json() == {
        "status": "completed",
        "follow_up_id": item["id"],
    }
    assert client.get("/v1/follow-ups?status=active").json()["items"] == []


@pytest.mark.parametrize("minutes", [5, 10, 15])
def test_follow_up_api_accepts_supported_snooze_intervals(client_and_store, minutes):
    client, store = client_and_store
    item = store.create("परत फोन करा", datetime.now(timezone.utc).isoformat())

    response = client.post(
        "/v1/follow-ups/snooze",
        json={"follow_up_id": item["id"], "minutes": minutes},
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "snoozed",
        "follow_up_id": item["id"],
        "minutes": minutes,
    }
    due = datetime.fromisoformat(store.list()[0]["due_at"])
    remaining = (due - datetime.now(timezone.utc)).total_seconds()
    assert minutes * 60 - 2 <= remaining <= minutes * 60 + 2


def test_follow_up_api_rejects_unsupported_snooze_and_unknown_item(client_and_store):
    client, store = client_and_store
    item = store.create("उद्या तपासा", datetime.now(timezone.utc).isoformat())

    invalid = client.post(
        "/v1/follow-ups/snooze",
        json={"follow_up_id": item["id"], "minutes": 20},
    )
    assert invalid.status_code == 400

    missing = client.post(
        "/v1/follow-ups/snooze",
        json={"follow_up_id": "missing-follow-up", "minutes": 5},
    )
    assert missing.status_code == 404

    assert store.list()[0]["due_at"] == item["due_at"]


def test_follow_up_api_does_not_snooze_completed_item(client_and_store):
    client, store = client_and_store
    item = store.create("काम पूर्ण", datetime.now(timezone.utc).isoformat())
    assert store.complete(item["id"]) is True

    response = client.post(
        "/v1/follow-ups/snooze",
        json={"follow_up_id": item["id"], "minutes": 5},
    )

    assert response.status_code == 404
    assert store.list(status="completed")[0]["status"] == "completed"
