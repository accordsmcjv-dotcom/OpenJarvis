"""Private SQLite storage and deterministic forecasts for predictive intelligence.

Only explicitly submitted signals are considered. This module does not inspect
chat history, collect activity in the background, train models, or take actions.
"""

from __future__ import annotations

import math
import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from statistics import median

_SECONDS_PER_DAY = 86400.0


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
        if not math.isfinite(confidence) or not 0 <= confidence <= 1:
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

    def signals(self, limit: int = 50) -> list[dict]:
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, category, detail, confidence, created_at
                   FROM predictive_signals
                   ORDER BY created_at DESC, id DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def suggestions(self, limit: int = 10) -> list[dict]:
        if not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50")
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT category, detail, confidence, created_at
                   FROM predictive_signals
                   ORDER BY category, created_at"""
            ).fetchall()

        grouped: dict[str, list[sqlite3.Row]] = {}
        for row in rows:
            grouped.setdefault(str(row["category"]), []).append(row)

        now = time.time()
        predictions: list[dict] = []
        for category, entries in grouped.items():
            if len(entries) < 2:
                continue
            timestamps = [float(entry["created_at"]) for entry in entries]
            intervals = [
                (later - earlier) / _SECONDS_PER_DAY
                for earlier, later in zip(timestamps, timestamps[1:])
                if later > earlier
            ]
            if not intervals:
                continue

            cadence_days = median(intervals)
            if cadence_days <= 0:
                continue
            deviations = [abs(interval - cadence_days) for interval in intervals]
            mean_deviation = sum(deviations) / len(deviations)
            regularity = max(
                0.0,
                min(1.0, 1.0 - mean_deviation / max(cadence_days, 1.0)),
            )
            average_confidence = sum(
                float(entry["confidence"]) for entry in entries
            ) / len(entries)
            last_seen = timestamps[-1]
            age_days = max(0.0, (now - last_seen) / _SECONDS_PER_DAY)
            freshness = math.exp(-age_days / max(cadence_days * 2, 7.0))
            forecast_confidence = max(
                0.0,
                min(1.0, average_confidence * (0.65 + 0.35 * regularity) * freshness),
            )
            expected_at = last_seen + cadence_days * _SECONDS_PER_DAY
            window_days = max(1.0, cadence_days * 0.2)
            predictions.append(
                {
                    "category": category,
                    "occurrences": len(entries),
                    "confidence": round(forecast_confidence, 3),
                    "regularity": round(regularity, 3),
                    "cadence_days": round(cadence_days, 2),
                    "last_seen": last_seen,
                    "next_expected_at": expected_at,
                    "window_start": expected_at - window_days * _SECONDS_PER_DAY,
                    "window_end": expected_at + window_days * _SECONDS_PER_DAY,
                    "days_until": round((expected_at - now) / _SECONDS_PER_DAY, 1),
                    "trend": (
                        "increasing"
                        if len(intervals) >= 2 and intervals[-1] < intervals[-2] * 0.8
                        else "decreasing"
                        if len(intervals) >= 2 and intervals[-1] > intervals[-2] * 1.2
                        else "stable"
                    ),
                    "recent_details": [str(entry["detail"]) for entry in entries[-3:]],
                    "suggestion": (
                        f"'{category}' हा संदर्भ साधारण दर "
                        f"{cadence_days:.1f} दिवसांनी पुन्हा दिसतो."
                    ),
                }
            )
        predictions.sort(
            key=lambda item: (
                item["confidence"] * math.log1p(item["occurrences"]),
                item["last_seen"],
            ),
            reverse=True,
        )
        return predictions[:limit]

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
