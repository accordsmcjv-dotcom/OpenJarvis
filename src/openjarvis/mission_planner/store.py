"""SQLite-backed storage and progression rules for multi-step missions."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_STEP_STATUSES = {"pending", "in_progress", "completed", "failed", "skipped"}
_MISSION_STATUSES = {"active", "completed", "failed", "paused"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MissionPlannerStore:
    """Owns an isolated SQLite database for missions and their ordered steps."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "mission_planner.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS missions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                objective TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )"""
        )
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS mission_steps (
                id TEXT PRIMARY KEY,
                mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(mission_id, position)
            )"""
        )
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.commit()

    def create_mission(
        self, title: str, objective: str, steps: list[dict[str, str]]
    ) -> dict[str, Any]:
        title = title.strip()
        objective = objective.strip()
        if not title or len(title) > 180:
            raise ValueError("title must contain 1 to 180 characters")
        if len(objective) > 4000:
            raise ValueError("objective must be at most 4000 characters")
        if not isinstance(steps, list) or not 1 <= len(steps) <= 50:
            raise ValueError("a mission must contain between 1 and 50 steps")
        normalized: list[tuple[str, str]] = []
        for step in steps:
            if not isinstance(step, dict):
                raise ValueError("each step must be an object")
            step_title = str(step.get("title", "")).strip()
            description = str(step.get("description", "")).strip()
            if not step_title or len(step_title) > 180:
                raise ValueError("each step title must contain 1 to 180 characters")
            if len(description) > 4000:
                raise ValueError("step description must be at most 4000 characters")
            normalized.append((step_title, description))

        mission_id = uuid.uuid4().hex
        timestamp = _now()
        with self._conn:
            self._conn.execute(
                "INSERT INTO missions VALUES (?, ?, ?, 'active', ?, ?)",
                (mission_id, title, objective, timestamp, timestamp),
            )
            for position, (step_title, description) in enumerate(normalized):
                self._conn.execute(
                    """INSERT INTO mission_steps
                    (id, mission_id, position, title, description, status, result,
                     updated_at)
                    VALUES (?, ?, ?, ?, ?, 'pending', '', ?)""",
                    (
                        uuid.uuid4().hex,
                        mission_id,
                        position,
                        step_title,
                        description,
                        timestamp,
                    ),
                )
        return self.get_mission(mission_id)  # type: ignore[return-value]

    def list_missions(self, status: str = "", limit: int = 50) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        if status and status not in _MISSION_STATUSES:
            raise ValueError("unsupported mission status")
        query = "SELECT * FROM missions"
        params: list[Any] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = self._conn.execute(query, params).fetchall()
        return [self._with_steps(row) for row in rows]

    def get_mission(self, mission_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM missions WHERE id = ?", (mission_id,)
        ).fetchone()
        return self._with_steps(row) if row else None

    def next_step(self, mission_id: str) -> dict[str, Any] | None:
        mission = self.get_mission(mission_id)
        if mission is None:
            return None
        return next(
            (
                step
                for step in mission["steps"]
                if step["status"] in {"pending", "in_progress"}
            ),
            None,
        )

    def update_step(
        self, mission_id: str, step_id: str, status: str, result: str = ""
    ) -> dict[str, Any]:
        if status not in _STEP_STATUSES:
            raise ValueError("unsupported step status")
        if len(result) > 8000:
            raise ValueError("result must be at most 8000 characters")
        mission = self.get_mission(mission_id)
        if mission is None:
            raise KeyError("mission not found")
        steps = mission["steps"]
        index = next((i for i, item in enumerate(steps) if item["id"] == step_id), None)
        if index is None:
            raise KeyError("step not found")
        current = steps[index]
        retrying_failed_mission = (
            mission["status"] == "failed"
            and current["status"] == "failed"
            and status == "in_progress"
        )
        if mission["status"] != "active" and not retrying_failed_mission:
            raise ValueError("mission must be active before updating a step")
        allowed = {
            "pending": {"in_progress", "skipped"},
            "in_progress": {"completed", "failed"},
            "failed": {"in_progress", "skipped"},
            "completed": set(),
            "skipped": set(),
        }
        if status not in allowed[current["status"]]:
            raise ValueError(f"cannot change step from {current['status']} to {status}")
        if status == "in_progress" and any(
            step["status"] not in {"completed", "skipped"} for step in steps[:index]
        ):
            raise ValueError("previous steps must be completed or skipped first")
        timestamp = _now()
        with self._conn:
            self._conn.execute(
                """UPDATE mission_steps SET status = ?, result = ?, updated_at = ?
                WHERE id = ? AND mission_id = ?""",
                (status, result.strip(), timestamp, step_id, mission_id),
            )
            updated_steps = self._conn.execute(
                "SELECT status FROM mission_steps WHERE mission_id = ?", (mission_id,)
            ).fetchall()
            statuses = [row["status"] for row in updated_steps]
            mission_status = (
                "completed"
                if all(s in {"completed", "skipped"} for s in statuses)
                else "failed"
                if "failed" in statuses
                else "active"
            )
            self._conn.execute(
                "UPDATE missions SET status = ?, updated_at = ? WHERE id = ?",
                (mission_status, timestamp, mission_id),
            )
        return self.get_mission(mission_id)  # type: ignore[return-value]

    def set_mission_status(self, mission_id: str, status: str) -> dict[str, Any]:
        if status not in {"active", "paused"}:
            raise ValueError("mission status can only be active or paused")
        mission = self.get_mission(mission_id)
        if mission is None:
            raise KeyError("mission not found")
        if mission["status"] not in {"active", "paused"}:
            raise ValueError("completed or failed missions cannot be paused or resumed")
        with self._conn:
            self._conn.execute(
                "UPDATE missions SET status = ?, updated_at = ? WHERE id = ?",
                (status, _now(), mission_id),
            )
        return self.get_mission(mission_id)  # type: ignore[return-value]

    def delete_mission(self, mission_id: str) -> bool:
        with self._conn:
            cursor = self._conn.execute(
                "DELETE FROM missions WHERE id = ?", (mission_id,)
            )
        return cursor.rowcount > 0

    def close(self) -> None:
        self._conn.close()

    def _with_steps(self, mission_row: sqlite3.Row) -> dict[str, Any]:
        mission = dict(mission_row)
        rows = self._conn.execute(
            "SELECT * FROM mission_steps WHERE mission_id = ? ORDER BY position",
            (mission["id"],),
        ).fetchall()
        mission["steps"] = [dict(row) for row in rows]
        mission["progress"] = (
            sum(s["status"] in {"completed", "skipped"} for s in mission["steps"])
            / len(mission["steps"])
        )
        return mission


_default_store: MissionPlannerStore | None = None


def get_mission_planner_store() -> MissionPlannerStore:
    global _default_store
    if _default_store is None:
        _default_store = MissionPlannerStore()
    return _default_store
