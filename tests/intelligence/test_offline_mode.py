"""Tests for safe online/offline inference selection."""

from __future__ import annotations

import pytest

from openjarvis.core.config import JarvisConfig
from openjarvis.engine._base import InferenceEngine
from openjarvis.intelligence.offline_mode import (
    OfflineIntelligenceMode,
    OfflineModelUnavailable,
)


class _Engine(InferenceEngine):
    def __init__(self, *, cloud: bool, models: list[str], healthy: bool = True):
        self.is_cloud = cloud
        self._models = models
        self._healthy = healthy

    def generate(self, messages, *, model, **kwargs):  # noqa: ANN001, ANN003
        return {"content": "ok", "usage": {}}

    async def stream(self, messages, *, model, **kwargs):  # noqa: ANN001, ANN003
        yield "ok"

    def list_models(self):
        return self._models

    def health(self):
        return self._healthy


@pytest.fixture
def config():
    cfg = JarvisConfig()
    cfg.intelligence.default_model = "gemini-2.5-flash"
    cfg.intelligence.fallback_model = "qwen3:1.7b"
    return cfg


def _mode(config, engines):
    return OfflineIntelligenceMode(config, engine_discovery=lambda _cfg: engines)


def test_offline_selects_only_installed_local_fallback(config):
    local = _Engine(cloud=False, models=["qwen3:1.7b"])
    cloud = _Engine(cloud=True, models=["gemini-2.5-flash"])
    selected = _mode(config, [("cloud", cloud), ("ollama", local)]).select_engine(
        internet_available=False,
        model="gemini-2.5-flash",
    )
    assert selected.engine_key == "ollama"
    assert selected.model == "qwen3:1.7b"
    assert selected.offline is True


def test_offline_never_uses_healthy_cloud_engine(config):
    cloud = _Engine(cloud=True, models=["gemini-2.5-flash"])
    with pytest.raises(OfflineModelUnavailable, match="No healthy local engine"):
        _mode(config, [("cloud", cloud)]).select_engine(internet_available=False)


def test_offline_requires_explicit_fallback_model(config):
    config.intelligence.fallback_model = ""
    local = _Engine(cloud=False, models=["qwen3:1.7b"])
    with pytest.raises(OfflineModelUnavailable, match="fallback_model"):
        _mode(config, [("ollama", local)]).select_engine(internet_available=False)


def test_offline_requires_fallback_model_to_be_installed(config):
    local = _Engine(cloud=False, models=["llama3.2:1b"])
    with pytest.raises(OfflineModelUnavailable, match="qwen3:1.7b"):
        _mode(config, [("ollama", local)]).select_engine(internet_available=False)


def test_inspect_reports_offline_readiness(config):
    local = _Engine(cloud=False, models=["qwen3:1.7b"])
    cloud = _Engine(cloud=True, models=["gemini-2.5-flash"])
    status = _mode(config, [("ollama", local), ("cloud", cloud)]).inspect(
        internet_available=False
    )
    assert status.mode == "offline"
    assert status.local_engines == ("ollama",)
    assert status.cloud_engines == ("cloud",)
    assert status.local_fallback_ready is True


def test_inspect_reports_offline_unavailable(config):
    cloud = _Engine(cloud=True, models=["gemini-2.5-flash"])
    status = _mode(config, [("cloud", cloud)]).inspect(internet_available=False)
    assert status.mode == "offline_unavailable"
    assert status.local_fallback_ready is False


def test_online_uses_configured_model_and_available_engine(config):
    cloud = _Engine(cloud=True, models=["gemini-2.5-flash"])
    local = _Engine(cloud=False, models=["qwen3:1.7b"])
    selected = _mode(config, [("cloud", cloud), ("ollama", local)]).select_engine(
        internet_available=True
    )
    assert selected.engine_key == "cloud"
    assert selected.model == "gemini-2.5-flash"
    assert selected.offline is False


def test_online_cloud_model_does_not_route_to_local_engine(config):
    local = _Engine(cloud=False, models=["qwen3:1.7b"])
    cloud = _Engine(cloud=True, models=["gemini-2.5-flash"])
    selected = _mode(config, [("ollama", local), ("cloud", cloud)]).select_engine(
        internet_available=True
    )
    assert selected.engine_key == "cloud"
    assert selected.model == "gemini-2.5-flash"
