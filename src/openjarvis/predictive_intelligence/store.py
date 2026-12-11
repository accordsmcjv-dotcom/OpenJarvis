"""Private SQLite storage and deterministic suggestions for predictive intelligence.

Only explicitly submitted signals are considered. This module does not inspect
chat history, train models, or take actions automatically.
"""

from __future__ import annotations

import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PredictiveSignal:
    id: str
    category: str
    detail: str
    confidence: float
    created_at: float


class PredictiveStore:
    """Owns a dedicated SQLite database for user-approved prediction signals."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS predictive_signals (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
                    created_at REAL NOT NULL
                )"""
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_predictive_category_time "
                "ON predictive_signals(category, created_at)"
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def add_signal(
        self, category: str, detail: str, confidence: float
    ) -> PredictiveSignal:
        category = category.strip()
        detail = detail.strip()
        if not category or len(category) > 80:
            raise ValueError("category must contain 1 to 80 characters")
        if not detail or len(detail) > 1000:
            raise ValueError("detail must contain 1 to 1000 characters")
        if not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        signal = PredictiveSignal(
            uuid.uuid4().hex, category, detail, confidence, time.time()
        )
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO predictive_signals("
                "id, category, detail, confidence, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    signal.id,
                    signal.category,
                    signal.detail,
                    signal.confidence,
                    signal.created_at,
                ),
            )
        return signal

    def suggestions(self, limit: int = 10) -> list[dict]:
        if not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50")
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT category, COUNT(*) AS occurrences,
                          AVG(confidence) AS confidence, MAX(created_at) AS last_seen
                   FROM predictive_signals
                   GROUP BY category
                   HAVING COUNT(*) >= 2
                   ORDER BY (COUNT(*) * AVG(confidence)) DESC, last_seen DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
        return [
            {
                "category": row["category"],
                "occurrences": row["occurrences"],
                "confidence": round(float(row["confidence"]), 3),
                "last_seen": row["last_seen"],
                "suggestion": f"तुमच्या नोंदींमध्ये '{row['category']}' हा संदर्भ पुन्हा दिसतो.",
            }
            for row in rows
        ]

    def delete_signal(self, signal_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM predictive_signals WHERE id = ?", (signal_id,)
            )
            return cursor.rowcount > 0

    def clear(self) -> int:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM predictive_signals")
            return cursor.rowcount
