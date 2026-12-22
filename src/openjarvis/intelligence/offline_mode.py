"""Safe online/offline inference selection for personal-device assistants.

The host application supplies its current internet-connectivity signal. This
keeps platform-specific connectivity APIs (Android, desktop, etc.) out of the
Python inference core and makes offline routing deterministic and testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from openjarvis.core.config import JarvisConfig
from openjarvis.engine._base import InferenceEngine
from openjarvis.engine._discovery import discover_engines


class OfflineModelUnavailable(RuntimeError):
    """Raised when no healthy local engine has the configured fallback model."""


@dataclass(frozen=True, slots=True)
class EngineSelection:
    """The engine and model selected for one inference request."""

    engine_key: str
    engine: InferenceEngine
    model: str
    offline: bool


@dataclass(frozen=True, slots=True)
class OfflineIntelligenceStatus:
    """Observable online/offline readiness for UI and diagnostics."""

    mode: str
    internet_available: bool
    local_engines: tuple[str, ...]
    cloud_engines: tuple[str, ...]
    fallback_model: str
    local_fallback_ready: bool
    message: str


class OfflineIntelligenceMode:
    """Select a local fallback without ever routing offline requests to cloud.

    The host application's connectivity monitor supplies internet_available.
    A successful DNS lookup or a configured URL is not proof of internet access.
    """

    def __init__(
        self,
        config: JarvisConfig,
        *,
        engine_discovery: Callable[
            [JarvisConfig], list[tuple[str, InferenceEngine]]
        ] = discover_engines,
    ) -> None:
        self._config = config
        self._engine_discovery = engine_discovery

    def _engines(self) -> list[tuple[str, InferenceEngine]]:
        return self._engine_discovery(self._config)

    @staticmethod
    def _available_models(engine: InferenceEngine) -> set[str]:
        try:
            return set(engine.list_models())
        except Exception:
            return set()

    def inspect(self, *, internet_available: bool) -> OfflineIntelligenceStatus:
        """Return readiness details without sending an inference request."""
        engines = self._engines()
        local = tuple(key for key, engine in engines if not engine.is_cloud)
        cloud = tuple(key for key, engine in engines if engine.is_cloud)
        fallback = self._config.intelligence.fallback_model.strip()
        local_ready = bool(
            fallback
            and any(
                not engine.is_cloud
                and engine.can_serve(fallback)
                and fallback in self._available_models(engine)
                for _, engine in engines
            )
        )

        if internet_available:
            mode = "online"
            message = "Internet is available."
        elif local_ready:
            mode = "offline"
            message = f"Offline mode ready with local model {fallback}."
        else:
            mode = "offline_unavailable"
            message = (
                "Internet is unavailable and no healthy local engine has the "
                "configured fallback model."
            )

        return OfflineIntelligenceStatus(
            mode=mode,
            internet_available=internet_available,
            local_engines=local,
            cloud_engines=cloud,
            fallback_model=fallback,
            local_fallback_ready=local_ready,
            message=message,
        )

    def select_engine(
        self,
        *,
        internet_available: bool,
        model: str | None = None,
    ) -> EngineSelection:
        """Select a healthy engine; offline requests are strictly local.

        Offline requests always use intelligence.fallback_model rather than
        attempting to run a cloud model ID on a local backend. The fallback
        must be explicitly configured and present in the engine's model list.
        """
        engines = self._engines()
        if not internet_available:
            fallback = self._config.intelligence.fallback_model.strip()
            if not fallback:
                raise OfflineModelUnavailable(
                    "Set [intelligence].fallback_model to an installed local model."
                )
            for key, engine in engines:
                if engine.is_cloud or not engine.can_serve(fallback):
                    continue
                if fallback in self._available_models(engine):
                    return EngineSelection(key, engine, fallback, True)
            raise OfflineModelUnavailable(
                f"No healthy local engine has fallback model {fallback!r}. "
                "Start a local engine and install that model."
            )

        selected_model = (model or self._config.intelligence.default_model).strip()
        for key, engine in engines:
            if not selected_model:
                return EngineSelection(key, engine, "", False)
            if engine.is_cloud and engine.can_serve(selected_model):
                return EngineSelection(key, engine, selected_model, False)
            if (
                not engine.is_cloud
                and engine.can_serve(selected_model)
                and selected_model in self._available_models(engine)
            ):
                return EngineSelection(key, engine, selected_model, False)
        raise OfflineModelUnavailable(
            f"No healthy inference engine is available for {selected_model!r}."
        )


__all__ = [
    "EngineSelection",
    "OfflineIntelligenceMode",
    "OfflineIntelligenceStatus",
    "OfflineModelUnavailable",
]

# CI refresh after main-base integration.
