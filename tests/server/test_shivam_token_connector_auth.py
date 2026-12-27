"""Route-level regression for connectors that use personal API tokens."""

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_todoist_personal_token_is_persisted_by_connector_router(monkeypatch, tmp_path):
    import openjarvis.core.config as config_module
    import openjarvis.connectors.todoist as todoist_module
    import openjarvis.server.connectors_router as router_module
    from openjarvis.core.registry import ConnectorRegistry
    from openjarvis.server.connectors_router import create_connectors_router

    monkeypatch.setattr(config_module, "DEFAULT_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(todoist_module, "_DEFAULT_CREDENTIALS_PATH", str(tmp_path / "todoist.json"))  # noqa: E501
    ConnectorRegistry.register_value("todoist", todoist_module.TodoistConnector)
    router_module._instances.pop("todoist", None)
    monkeypatch.setattr(router_module, "_start_sync", lambda *_args: "queued")
    app = FastAPI()
    app.include_router(create_connectors_router())
    try:
        with TestClient(app) as client:
            response = client.post("/v1/connectors/todoist/connect", json={"token": "test-personal-token"})  # noqa: E501
            assert response.status_code == 200, response.text
            assert response.json()["connected"] is True
            assert response.json()["sync_status"] == "queued"
        connector = router_module._instances["todoist"]
        assert connector.is_connected()
        assert connector._token == "test-personal-token"
    finally:
        router_module._instances.pop("todoist", None)
        ConnectorRegistry.unregister("todoist") if ConnectorRegistry.contains("todoist") else None  # noqa: E501
