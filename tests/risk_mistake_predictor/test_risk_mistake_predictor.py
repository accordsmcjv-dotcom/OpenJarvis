"""Focused tests for risk scoring, omission checks, persistence, and API."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.risk_mistake_predictor import RiskStore
from openjarvis.server.risk_mistake_routes import router


def test_risk_score_and_missing_safeguards_are_explained(tmp_path):
    store = RiskStore(tmp_path / "risk.sqlite3")
    item = store.create(title="Launch", likelihood=5, impact=5)
    assert item["risk_score"] == 25
    assert item["risk_level"] == "critical"
    assert item["mistake_count"] == 6
    assert {entry["field"] for entry in item["omissions"]} == {
        "owner",
        "deadline",
        "budget",
        "dependencies",
        "backup_plan",
        "confirmation",
    }


def test_complete_checklist_reduces_omissions(tmp_path):
    store = RiskStore(tmp_path / "risk.sqlite3")
    item = store.create(
        title="Pay invoice",
        likelihood=2,
        impact=2,
        owner="Me",
        deadline="Friday",
        budget="₹500",
        dependencies="Invoice received",
        backup_plan="Pay online or at bank",
        confirmation="Account verified",
    )
    assert item["risk_level"] == "low"
    assert item["omissions"] == []


def test_validation_rejects_bad_scores_and_fields(tmp_path):
    store = RiskStore(tmp_path / "risk.sqlite3")
    for kwargs in (
        {"title": ""},
        {"title": "X", "likelihood": 0},
        {"title": "X", "impact": 6},
        {"title": "X", "likelihood": True},
    ):
        try:
            store.create(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected validation failure for {kwargs}")


def test_database_isolation_status_and_delete(tmp_path):
    one = RiskStore(tmp_path / "one.sqlite3")
    two = RiskStore(tmp_path / "two.sqlite3")
    item = one.create(title="Plan")
    assert two.list() == []
    assert one.set_status(item["id"], "reviewed")
    assert one.get(item["id"])["status"] == "reviewed"
    assert one.delete(item["id"])
    assert one.list() == []


def test_api_create_list_status_delete_and_clear(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.risk_mistake_store = RiskStore(tmp_path / "api.sqlite3")
    client = TestClient(app)
    created = client.post(
        "/v1/risk-mistake-predictor/assessments",
        json={"title": "Trip", "likelihood": 4, "impact": 3},
    )
    assert created.status_code == 200
    item_id = created.json()["assessment"]["id"]
    assert created.json()["assessment"]["risk_score"] == 12
    assert client.get("/v1/risk-mistake-predictor/assessments").json()["count"] == 1
    assert (
        client.patch(
            f"/v1/risk-mistake-predictor/assessments/{item_id}",
            json={"status": "reviewed"},
        ).status_code
        == 200
    )
    assert (
        client.delete(f"/v1/risk-mistake-predictor/assessments/{item_id}").status_code
        == 200
    )
    assert (
        client.delete("/v1/risk-mistake-predictor/assessments").json()["deleted"] == 0
    )


def test_api_rejects_invalid_payload_and_unknown_status(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.risk_mistake_store = RiskStore(tmp_path / "api.sqlite3")
    client = TestClient(app)
    assert (
        client.post(
            "/v1/risk-mistake-predictor/assessments",
            json={"title": "Bad", "impact": 9},
        ).status_code
        == 422
    )
    assert (
        client.get("/v1/risk-mistake-predictor/assessments?status=unknown").status_code
        == 422
    )
