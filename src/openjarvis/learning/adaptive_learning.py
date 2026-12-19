"""User-controlled adaptive learning preferences and explicit feedback history.

This module stores only settings and feedback submitted through its own API.
It never ingests chat transcripts or changes model weights automatically.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_MODES = {"manual", "suggestions"}
_SIGNALS = {"positive", "negative", "correction"}
_MAX_TEXT = 500


class AdaptiveLearningStore:
    """Own SQLite store for opt-in adaptive preferences and explicit feedback."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "adaptive_learning.db")
        path = Path(db_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), timeout=10, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS adaptive_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                enabled INTEGER NOT NULL DEFAULT 0,
                mode TEXT NOT NULL DEFAULT 'manual',
                preferences TEXT NOT NULL DEFAULT '{}',
                updated_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS adaptive_feedback (
                id TEXT PRIMARY KEY,
                signal TEXT NOT NULL,
                category TEXT NOT NULL,
                note TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_adaptive_feedback_created "
            "ON adaptive_feedback(created_at)"
        )
        self._conn.execute(
            "INSERT OR IGNORE INTO adaptive_profile "
            "(id, enabled, mode, preferences, updated_at) "
            "VALUES (1, 0, 'manual', '{}', ?)",
            (datetime.now(timezone.utc).isoformat(),),
        )
        self._conn.commit()

    def get_profile(self) -> dict[str, Any]:
        row = self._conn.execute("SELECT * FROM adaptive_profile WHERE id=1").fetchone()
        return {
            "enabled": bool(row["enabled"]),
            "mode": row["mode"],
            "preferences": json.loads(row["preferences"]),
            "updated_at": row["updated_at"],
        }

    def update_profile(
        self,
        *,
        enabled: bool,
        mode: str = "manual",
        preferences: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be a boolean")
        if mode not in _MODES:
            raise ValueError("mode must be manual or suggestions")
        if preferences is None:
            preferences = {}
        if not isinstance(preferences, dict):
            raise ValueError("preferences must be an object")
        encoded = json.dumps(preferences, ensure_ascii=False, separators=(",", ":"))
        if len(encoded) > 4000:
            raise ValueError("preferences exceed 4000 characters")
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            "UPDATE adaptive_profile SET enabled=?, mode=?, preferences=?, "
            "updated_at=? WHERE id=1",
            (int(enabled), mode, encoded, now),
        )
        self._conn.commit()
        return self.get_profile()

    def record_feedback(
        self, *, signal: str, category: str, note: str = ""
    ) -> dict[str, Any]:
        if signal not in _SIGNALS:
            raise ValueError("signal must be positive, negative, or correction")
        for value, field in ((category, "category"), (note, "note")):
            if not isinstance(value, str):
                raise ValueError(f"{field} must be text")
            if len(value.strip()) > _MAX_TEXT:
                raise ValueError(f"{field} exceeds {_MAX_TEXT} characters")
        category = category.strip()
        note = note.strip()
        if not category:
            raise ValueError("category is required")
        item = {
            "id": uuid.uuid4().hex,
            "signal": signal,
            "category": category,
            "note": note,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._conn.execute(
            "INSERT INTO adaptive_feedback VALUES (?, ?, ?, ?, ?)",
            (item["id"], signal, category, note, item["created_at"]),
        )
        self._conn.commit()
        return item

    def list_feedback(self, limit: int = 50) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        rows = self._conn.execute(
            "SELECT * FROM adaptive_feedback ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]

    def suggestions(self) -> dict[str, Any]:
        """Summarize explicit feedback into reviewable, non-applied suggestions."""
        profile = self.get_profile()
        if not profile["enabled"] or profile["mode"] != "suggestions":
            return {"enabled": profile["enabled"], "suggestions": []}
        rows = self._conn.execute(
            """SELECT category,
                      SUM(CASE WHEN signal='positive' THEN 1 ELSE 0 END) AS positive,
                      SUM(CASE WHEN signal='negative' THEN 1 ELSE 0 END) AS negative,
                      SUM(CASE WHEN signal='correction' THEN 1 ELSE 0 END)
                      AS corrections
               FROM adaptive_feedback GROUP BY category"""
        ).fetchall()
        suggestions = []
        for row in rows:
            positive = int(row["positive"] or 0)
            negative = int(row["negative"] or 0)
            corrections = int(row["corrections"] or 0)
            total = positive + negative + corrections
            if total < 2:
                continue
            if negative + corrections > positive:
                suggestions.append(
                    {
                        "category": row["category"],
                        "action": "review_preference",
                        "reason": (
                            "Negative feedback or corrections "
                            "outweigh positive feedback."
                        ),
                        "counts": {
                            "positive": positive,
                            "negative": negative,
                            "corrections": corrections,
                        },
                    }
                )
            elif positive >= 2 and positive > negative + corrections:
                suggestions.append(
                    {
                        "category": row["category"],
                        "action": "reinforce_preference",
                        "reason": (
                            "Repeated positive feedback supports this preference."
                        ),
                        "counts": {
                            "positive": positive,
                            "negative": negative,
                            "corrections": corrections,
                        },
                    }
                )
        return {"enabled": True, "suggestions": suggestions}

    def close(self) -> None:
        self._conn.close()


_default_store: AdaptiveLearningStore | None = None


def get_adaptive_learning_store() -> AdaptiveLearningStore:
    global _default_store
    if _default_store is None:
        _default_store = AdaptiveLearningStore()
    return _default_store


__all__ = ["AdaptiveLearningStore", "get_adaptive_learning_store"]
