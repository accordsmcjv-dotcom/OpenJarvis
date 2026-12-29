"""Persistent task planning and automatic daily work organization.

The planner ranks work deterministically by priority, deadline urgency, and
age. It schedules estimated work into a requested working window; it never
executes tasks or changes external calendars.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

_PRIORITIES = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
_STATUSES = {"todo", "in_progress", "done", "cancelled"}


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class WorkOrganizerError(ValueError):
    """Raised when a work item or planning request is invalid."""


class WorkOrganizerStore:
    """SQLite-backed work-item store and deterministic daily planner."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS work_items (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'todo',
                priority TEXT NOT NULL DEFAULT 'medium',
                due_at TEXT,
                estimate_minutes INTEGER NOT NULL DEFAULT 30,
                tags TEXT NOT NULL DEFAULT '[]',
                project TEXT NOT NULL DEFAULT '',
                scheduled_start TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_work_items_status_due "
            "ON work_items(status, due_at)"
        )
        self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @staticmethod
    def _validate(payload: dict[str, Any], *, creating: bool = False) -> dict[str, Any]:
        data = dict(payload)
        if creating and not str(data.get("title", "")).strip():
            raise WorkOrganizerError("title is required")
        required_fields = (
            "title",
            "description",
            "status",
            "priority",
            "estimate_minutes",
            "tags",
            "project",
        )
        for field in required_fields:
            if field in data and data[field] is None:
                raise WorkOrganizerError(f"{field} cannot be null")
        if "title" in data:
            data["title"] = str(data["title"]).strip()
            if not data["title"]:
                raise WorkOrganizerError("title cannot be empty")
            if len(data["title"]) > 240:
                raise WorkOrganizerError("title cannot exceed 240 characters")
        if "description" in data and len(str(data["description"])) > 10000:
            raise WorkOrganizerError("description cannot exceed 10000 characters")
        if "project" in data and len(str(data["project"])) > 160:
            raise WorkOrganizerError("project cannot exceed 160 characters")
        if "status" in data and data["status"] not in _STATUSES:
            raise WorkOrganizerError(
                "status must be todo, in_progress, done, or cancelled"
            )
        if "priority" in data and data["priority"] not in _PRIORITIES:
            raise WorkOrganizerError("priority must be urgent, high, medium, or low")
        if "estimate_minutes" in data:
            try:
                estimate = int(data["estimate_minutes"])
            except (TypeError, ValueError) as exc:
                raise WorkOrganizerError("estimate_minutes must be an integer") from exc
            if estimate < 5 or estimate > 1440:
                raise WorkOrganizerError("estimate_minutes must be between 5 and 1440")
            data["estimate_minutes"] = estimate
        if "tags" in data:
            if not isinstance(data["tags"], list) or not all(
                isinstance(tag, str) for tag in data["tags"]
            ):
                raise WorkOrganizerError("tags must be a list of strings")
            data["tags"] = sorted({tag.strip() for tag in data["tags"] if tag.strip()})
            if len(data["tags"]) > 30 or any(len(tag) > 80 for tag in data["tags"]):
                raise WorkOrganizerError(
                    "tags must contain at most 30 labels of 80 characters"
                )
        for field in ("due_at", "scheduled_start"):
            if field in data and data[field]:
                try:
                    datetime.fromisoformat(str(data[field]).replace("Z", "+00:00"))
                except ValueError as exc:
                    raise WorkOrganizerError(
                        f"{field} must be an ISO-8601 datetime"
                    ) from exc
        allowed = {
            "title",
            "description",
            "status",
            "priority",
            "due_at",
            "estimate_minutes",
            "tags",
            "project",
            "scheduled_start",
        }
        unknown = set(data) - allowed
        if unknown:
            names = ", ".join(sorted(unknown))
            raise WorkOrganizerError(f"unsupported fields: {names}")
        return data

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["tags"] = json.loads(item["tags"])
        return item

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = self._validate(payload, creating=True)
        now = _now()
        item = {
            "id": uuid.uuid4().hex,
            "title": data["title"],
            "description": data.get("description", ""),
            "status": data.get("status", "todo"),
            "priority": data.get("priority", "medium"),
            "due_at": data.get("due_at"),
            "estimate_minutes": data.get("estimate_minutes", 30),
            "tags": json.dumps(data.get("tags", [])),
            "project": data.get("project", ""),
            "scheduled_start": data.get("scheduled_start"),
            "created_at": now,
            "updated_at": now,
        }
        columns = ", ".join(item)
        placeholders = ", ".join("?" for _ in item)
        with self._lock:
            self._conn.execute(
                f"INSERT INTO work_items ({columns}) VALUES ({placeholders})",
                tuple(item.values()),
            )
            self._conn.commit()
            result = self.get(item["id"])
        assert result is not None
        return result

    def get(self, item_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM work_items WHERE id = ?", (item_id,)
            ).fetchone()
            return self._decode(row) if row else None

    def list_items(
        self,
        *,
        status: str | None = None,
        project: str | None = None,
        include_completed: bool = True,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if status:
            if status not in _STATUSES:
                raise WorkOrganizerError("invalid status filter")
            clauses.append("status = ?")
            params.append(status)
        elif not include_completed:
            clauses.append("status NOT IN ('done', 'cancelled')")
        if project:
            clauses.append("project = ?")
            params.append(project)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM work_items{where} ORDER BY "
                "CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 "
                "WHEN 'medium' THEN 2 ELSE 3 END, "
                "CASE WHEN due_at IS NULL THEN 1 ELSE 0 END, due_at, created_at",
                params,
            ).fetchall()
            return [self._decode(row) for row in rows]

    def update(self, item_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if not self.get(item_id):
            return None
        data = self._validate(payload)
        if not data:
            return self.get(item_id)
        if "tags" in data:
            data["tags"] = json.dumps(data["tags"])
        data["updated_at"] = _now()
        assignments = ", ".join(f"{key} = ?" for key in data)
        with self._lock:
            self._conn.execute(
                f"UPDATE work_items SET {assignments} WHERE id = ?",
                (*data.values(), item_id),
            )
            self._conn.commit()
            return self.get(item_id)

    def delete(self, item_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM work_items WHERE id = ?", (item_id,)
            )
            self._conn.commit()
            return cursor.rowcount > 0

    def plan_day(
        self,
        day: str,
        *,
        start_hour: int = 9,
        end_hour: int = 17,
        break_minutes: int = 15,
        apply: bool = False,
    ) -> dict[str, Any]:
        """Schedule eligible items into a work window, highest-value first."""
        try:
            plan_date = date.fromisoformat(day)
        except ValueError as exc:
            raise WorkOrganizerError("day must be YYYY-MM-DD") from exc
        if not (0 <= start_hour < end_hour <= 24):
            raise WorkOrganizerError(
                "working hours must satisfy 0 <= start_hour < end_hour <= 24"
            )
        if not (0 <= break_minutes <= 120):
            raise WorkOrganizerError("break_minutes must be between 0 and 120")

        candidates = [
            item
            for item in self.list_items(include_completed=False)
            if item["status"] in {"todo", "in_progress"} and not item["scheduled_start"]
        ]

        def rank(item: dict[str, Any]) -> tuple[Any, ...]:
            due = item["due_at"]
            urgency = 999999
            if due:
                due_date = datetime.fromisoformat(due.replace("Z", "+00:00")).date()
                urgency = (due_date - plan_date).days
            return (_PRIORITIES[item["priority"]], urgency, item["created_at"])

        candidates.sort(key=rank)
        cursor = datetime.combine(plan_date, time(hour=start_hour)).astimezone()
        finish_day = plan_date + timedelta(days=1) if end_hour == 24 else plan_date
        finish_hour = 0 if end_hour == 24 else end_hour
        finish = datetime.combine(finish_day, time(hour=finish_hour)).astimezone()
        scheduled: list[dict[str, Any]] = []
        deferred: list[dict[str, str]] = []
        for item in candidates:
            duration = timedelta(minutes=item["estimate_minutes"])
            if cursor + duration > finish:
                deferred.append({"id": item["id"], "title": item["title"]})
                continue
            start = cursor.isoformat(timespec="minutes")
            end = (cursor + duration).isoformat(timespec="minutes")
            if apply:
                self.update(item["id"], {"scheduled_start": start})
            scheduled.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "priority": item["priority"],
                    "start": start,
                    "end": end,
                    "estimate_minutes": item["estimate_minutes"],
                }
            )
            cursor += duration + timedelta(minutes=break_minutes)
        return {
            "day": plan_date.isoformat(),
            "applied": apply,
            "working_window": {
                "start": datetime.combine(
                    plan_date, time(hour=start_hour)
                ).astimezone().isoformat(),
                "end": datetime.combine(
                    finish_day, time(hour=finish_hour)
                ).astimezone().isoformat(),
            },
            "scheduled": scheduled,
            "deferred": deferred,
            "scheduled_minutes": sum(item["estimate_minutes"] for item in scheduled),
        }
