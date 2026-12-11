"""Store, metric collection, and API tests for Self Health Monitor."""

from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from openjarvis.self_health_monitor import SelfHealthMonitor
from openjarvis.server.self_health_routes import router


class FakeProcess:
    def memory_info(self):
        return SimpleNamespace(rss=1024)

    def create_time(self):
        return 100.0


def fake_psutil(monkeypatch, *, cpu=10.0, memory_percent=25.0, disk_percent=40.0):
    import openjarvis.self_health_monitor.monitor as module

    monkeypatch.setattr(module.psutil, "Process", FakeProcess)
    monkeypatch.setattr(module.psutil, "cpu_percent", lambda interval=None: cpu)
    monkeypatch.setattr(
        module.psutil,
        "virtual_memory",
        lambda: SimpleNamespace(total=8000, available=6000, percent=memory_percent),
    )
    monkeypatch.setattr(
        module.psutil,
        "disk_usage",
        lambda path: SimpleNamespace(
            total=10000,
            free=10000 - int(10000 * disk_percent / 100),
            percent=disk_percent,
        ),
    )
    monkeypatch.setattr(module.psutil, "cpu_count", lambda logical=True: 4)
    monkeypatch.setattr(module.time, "time", lambda: 200.0)


class HealthyEngine:
    def health(self):
        return True


class UnhealthyEngine:
    def health(self):
        return False


def test_collect_reports_host_metrics_and_healthy_engine(tmp_path, monkeypatch):
    fake_psutil(monkeypatch)
    monitor = SelfHealthMonitor(str(tmp_path / "health.db"))
    report = monitor.collect(HealthyEngine())
    assert report["status"] == "healthy"
    assert report["cpu"] == {"logical_cores": 4, "usage_percent": 10.0}
    assert report["memory"]["usage_percent"] == 25.0
    assert report["disk"]["usage_percent"] == 40.0
    assert report["engine"]["status"] == "healthy"


def test_resource_thresholds_and_engine_failure_are_reported(tmp_path, monkeypatch):
    fake_psutil(monkeypatch, cpu=96.0, memory_percent=97.0, disk_percent=99.0)
    monitor = SelfHealthMonitor(str(tmp_path / "health.db"))
    report = monitor.collect(UnhealthyEngine())
    assert report["status"] == "unhealthy"
    assert set(report["critical"]) == {"cpu", "memory", "disk", "engine"}


def test_missing_engine_is_not_reported_as_healthy(tmp_path, monkeypatch):
    fake_psutil(monkeypatch)
    report = SelfHealthMonitor(str(tmp_path / "health.db")).collect()
    assert report["engine"]["status"] == "not_configured"
    assert report["status"] == "degraded"
    assert "engine" in report["warnings"]


def test_history_persists_isolated_snapshots_and_limits(tmp_path, monkeypatch):
    fake_psutil(monkeypatch)
    first = SelfHealthMonitor(str(tmp_path / "first.db"))
    second = SelfHealthMonitor(str(tmp_path / "second.db"))
    item = first.run_check(HealthyEngine())
    assert first.latest()["id"] == item["id"]
    assert first.get_check(item["id"]) == item
    assert first.list_checks(limit=1) == [item]
    assert second.list_checks() == []
    assert first.clear_history() == 1
    assert first.latest() is None


def test_history_limit_validation(tmp_path):
    monitor = SelfHealthMonitor(str(tmp_path / "health.db"))
    for invalid in (0, 201, True, 1.5):
        try:
            monitor.list_checks(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid history limit must be rejected")


def test_api_check_history_current_and_clear(tmp_path, monkeypatch):
    fake_psutil(monkeypatch)
    app = FastAPI()
    app.include_router(router)
    app.state.self_health_monitor = SelfHealthMonitor(str(tmp_path / "api.db"))
    app.state.engine = HealthyEngine()
    client = TestClient(app)

    created = client.post("/v1/self-health/check")
    assert created.status_code == 200
    check_id = created.json()["item"]["id"]
    assert client.get("/v1/self-health/current").json()["item"]["id"] == check_id
    assert client.get("/v1/self-health/checks").json()["count"] == 1
    assert client.get(f"/v1/self-health/checks/{check_id}").status_code == 200
    assert client.delete("/v1/self-health/history").json()["deleted"] == 1
    assert client.get("/v1/self-health/current").status_code == 404


def test_api_rejects_missing_check_and_invalid_limit(tmp_path):
    app = FastAPI()
    app.include_router(router)
    app.state.self_health_monitor = SelfHealthMonitor(str(tmp_path / "api.db"))
    client = TestClient(app)
    assert client.get("/v1/self-health/current").status_code == 404
    assert client.get("/v1/self-health/checks?limit=0").status_code == 422
    assert client.get("/v1/self-health/checks/not-found").status_code == 404


class RaisingEngine:
    def health(self):
        raise RuntimeError("probe failed")


def test_engine_probe_exception_is_captured_without_crashing(tmp_path, monkeypatch):
    fake_psutil(monkeypatch)
    monitor = SelfHealthMonitor(str(tmp_path / "health.db"))
    report = monitor.collect(RaisingEngine())
    assert report["status"] == "unhealthy"
    assert report["engine"] == {"status": "unhealthy", "detail": "RuntimeError"}
    assert report["critical"] == ["engine"]


class UnprobeableEngine:
    pass


def test_engine_without_health_method_is_reported_as_unknown(tmp_path, monkeypatch):
    fake_psutil(monkeypatch)
    report = SelfHealthMonitor(str(tmp_path / "health.db")).collect(UnprobeableEngine())
    assert report["status"] == "degraded"
    assert report["engine"] == {"status": "unknown", "detail": ""}
    assert report["warnings"] == ["engine"]
