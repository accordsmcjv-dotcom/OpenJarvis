"""Route-level regression for connectors that use personal API tokens."""

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_todoist_personal_token_is_persisted_by_connector_router(monkeypatch, tmp_path):
    import openjarvis.core.config as config_module
    import openjarvis.server.connectors_router as router_module
    from openjarvis.core.registry import ConnectorRegistry
    from openjarvis.server.connectors_router import create_connectors_router

    monkeypatch.setattr(config_module, "DEFAULT_CONFIG_DIR", tmp_path)
    ConnectorRegistry.clear()
    router_module._ensure_connectors_registered()
    router_module._instances.pop("todoist", None)
    class _NoopThread:
        def __init__(self, target, daemon=False):
            self.target = target
            self.daemon = daemon

        def start(self):
            return None

        def is_alive(self):
            return False

        def join(self, timeout=None):
            return None

    monkeypatch.setattr(router_module.threading, "Thread", _NoopThread)
    app = FastAPI()
    app.include_router(create_connectors_router())
    try:
        with TestClient(app) as client:
            response = client.post(
                "/v1/connectors/todoist/connect", json={"token": "test-personal-token"}
            )  # noqa: E501
            assert response.status_code == 200, response.text
            assert response.json()["connected"] is True
            assert response.json()["sync_status"] == "started"
        connector = router_module._instances["todoist"]
        assert connector.is_connected()
        assert connector._token == "test-personal-token"
    finally:
        router_module._instances.pop("todoist", None)
        ConnectorRegistry.clear()
