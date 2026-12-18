"""Intelligence primitive — the model definition and catalog."""

from __future__ import annotations

from openjarvis.intelligence.model_catalog import (
    BUILTIN_MODELS,
    merge_discovered_models,
    register_builtin_models,
    resolve_model_id_for_engine,
)
from openjarvis.intelligence.offline_mode import (
    EngineSelection,
    OfflineIntelligenceMode,
    OfflineIntelligenceStatus,
    OfflineModelUnavailable,
)

__all__ = [
    "BUILTIN_MODELS",
    "EngineSelection",
    "OfflineIntelligenceMode",
    "OfflineIntelligenceStatus",
    "OfflineModelUnavailable",
    "merge_discovered_models",
    "register_builtin_models",
    "resolve_model_id_for_engine",
]
