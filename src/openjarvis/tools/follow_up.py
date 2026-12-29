"""Persistent follow-up reminders and tools.

Follow-ups are explicit user-approved reminders; this module never sends
messages or contacts third parties automatically.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from openjarvis.core.paths import get_config_dir
from openjarvis.core.registry import ToolRegistry
from openjarvis.core.types import ToolResult
from openjarvis.tools._stubs import BaseTool, ToolSpec


class FollowUpStore:
    """SQLite persistence for reminders tied to a person, message, or task."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "follow_ups.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS follow_ups (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                due_at TEXT NOT NULL,
                context TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_follow_ups_due "
            "ON follow_ups(status, due_at)"
        )
        self._conn.commit()

    @staticmethod
    def _parse_datetime(value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("due_at must be an ISO-8601 datetime with timezone")
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("due_at must be a valid ISO-8601 datetime") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("due_at must include a timezone offset")
        return parsed.astimezone(timezone.utc).isoformat()

    def create(
        self, title: str, due_at: str, *, context: str = "", source: str = ""
    ) -> dict[str, Any]:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title is required")
        if len(title.strip()) > 200:
            raise ValueError("title must contain at most 200 characters")
        if not isinstance(context, str) or len(context) > 2000:
            raise ValueError("context must be at most 2000 characters")
        if not isinstance(source, str) or len(source) > 200:
            raise ValueError("source must be at most 200 characters")
        due = self._parse_datetime(due_at)
        item = {
            "id": uuid.uuid4().hex[:12],
            "title": title.strip(),
            "due_at": due,
            "context": context.strip(),
            "source": source.strip(),
            "status": "active",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "completed_at": None,
        }
        self._conn.execute(
            "INSERT INTO follow_ups "
            "(id,title,due_at,context,source,status,created_at,completed_at) "
            "VALUES (:id,:title,:due_at,:context,:source,:status,"
            ":created_at,:completed_at)",
            item,
        )
        self._conn.commit()
        return item

    def list(
        self, *, status: str = "active", due_before: Optional[str] = None
    ) -> list[dict[str, Any]]:
        if status not in {"active", "completed", "all"}:
            raise ValueError("status must be active, completed, or all")
        sql = "SELECT * FROM follow_ups WHERE 1=1"
        params: list[str] = []
        if status != "all":
            sql += " AND status = ?"
            params.append(status)
        if due_before is not None:
            cutoff = self._parse_datetime(due_before)
            sql += " AND due_at <= ?"
            params.append(cutoff)
        sql += " ORDER BY due_at ASC"
        return [dict(row) for row in self._conn.execute(sql, params).fetchall()]

    def complete(self, follow_up_id: str) -> bool:
        cursor = self._conn.execute(
            """UPDATE follow_ups SET status='completed', completed_at=?
            WHERE id=? AND status='active'""",
            (datetime.now(timezone.utc).isoformat(), follow_up_id),
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def snooze(self, follow_up_id: str, minutes: int) -> bool:
        if isinstance(minutes, bool) or minutes not in {5, 10, 15}:
            raise ValueError("minutes must be 5, 10, or 15")
        due_at = (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()
        cursor = self._conn.execute(
            "UPDATE follow_ups SET due_at=? WHERE id=? AND status='active'",
            (due_at, follow_up_id),
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def update(
        self,
        follow_up_id: str,
        title: str,
        due_at: str,
        *,
        context: str = "",
        source: str = "",
    ) -> Optional[dict[str, Any]]:
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
            raise ValueError("title must contain 1 to 200 characters")
        if not isinstance(context, str) or len(context) > 2000:
            raise ValueError("context must be at most 2000 characters")
        if not isinstance(source, str) or len(source) > 200:
            raise ValueError("source must be at most 200 characters")
        due = self._parse_datetime(due_at)
        cursor = self._conn.execute(
            """UPDATE follow_ups SET title=?, due_at=?, context=?, source=?
            WHERE id=? AND status='active'""",
            (title.strip(), due, context.strip(), source.strip(), follow_up_id),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            return None
        row = self._conn.execute(
            "SELECT * FROM follow_ups WHERE id=?", (follow_up_id,)
        ).fetchone()
        return dict(row) if row else None

    def delete(self, follow_up_id: str) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM follow_ups WHERE id=? AND status='active'", (follow_up_id,)
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def close(self) -> None:
        self._conn.close()


_default_store: Optional[FollowUpStore] = None


def get_follow_up_store() -> FollowUpStore:
    global _default_store
    if _default_store is None:
        _default_store = FollowUpStore()
    return _default_store


@ToolRegistry.register("create_follow_up")
class CreateFollowUpTool(BaseTool):
    tool_id = "create_follow_up"

    def __init__(self, store: Optional[FollowUpStore] = None) -> None:
        self._store = store

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="create_follow_up",
            description=(
                "Create a persistent reminder to follow up with a person or on a task. "
                "Does not send messages."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "What needs follow-up."},
                    "due_at": {
                        "type": "string",
                        "description": (
                            "ISO-8601 due datetime including timezone, "
                            "e.g. 2026-12-08T10:00:00+05:30."
                        ),
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional reason or conversation context.",
                    },
                    "source": {
                        "type": "string",
                        "description": (
                            "Optional source such as a contact, email, or project."
                        ),
                    },
                },
                "required": ["title", "due_at"],
            },
            category="proactive",
        )

    def execute(self, **params: Any) -> ToolResult:
        try:
            item = (self._store or get_follow_up_store()).create(
                params.get("title", ""),
                params.get("due_at", ""),
                context=params.get("context", ""),
                source=params.get("source", ""),
            )
            return ToolResult(
                tool_name=self.spec.name,
                content=json.dumps(item),
                success=True,
                metadata={"follow_up_id": item["id"]},
            )
        except (ValueError, TypeError) as exc:
            return ToolResult(tool_name=self.spec.name, content=str(exc), success=False)


@ToolRegistry.register("list_follow_ups")
class ListFollowUpsTool(BaseTool):
    tool_id = "list_follow_ups"

    def __init__(self, store: Optional[FollowUpStore] = None) -> None:
        self._store = store

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="list_follow_ups",
            description=(
                "List active or completed follow-up reminders, optionally only "
                "those due by an ISO-8601 datetime."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["active", "completed", "all"],
                    },
                    "due_before": {
                        "type": "string",
                        "description": "Optional ISO-8601 datetime including timezone.",
                    },
                },
            },
            category="proactive",
        )

    def execute(self, **params: Any) -> ToolResult:
        try:
            items = (self._store or get_follow_up_store()).list(
                status=params.get("status", "active"),
                due_before=params.get("due_before"),
            )
            return ToolResult(
                tool_name=self.spec.name,
                content=json.dumps(items),
                success=True,
                metadata={"count": len(items)},
            )
        except (ValueError, TypeError) as exc:
            return ToolResult(tool_name=self.spec.name, content=str(exc), success=False)


@ToolRegistry.register("complete_follow_up")
class CompleteFollowUpTool(BaseTool):
    tool_id = "complete_follow_up"

    def __init__(self, store: Optional[FollowUpStore] = None) -> None:
        self._store = store

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="complete_follow_up",
            description="Mark an active follow-up reminder as completed.",
            parameters={
                "type": "object",
                "properties": {"follow_up_id": {"type": "string"}},
                "required": ["follow_up_id"],
            },
            category="proactive",
        )

    def execute(self, **params: Any) -> ToolResult:
        follow_up_id = params.get("follow_up_id", "")
        if not isinstance(follow_up_id, str) or not follow_up_id.strip():
            return ToolResult(
                tool_name=self.spec.name,
                content="follow_up_id is required",
                success=False,
            )
        completed = (self._store or get_follow_up_store()).complete(follow_up_id)
        return ToolResult(
            tool_name=self.spec.name,
            content=(
                "Follow-up completed." if completed else "Active follow-up not found."
            ),
            success=completed,
            metadata={"follow_up_id": follow_up_id, "completed": completed},
        )


@ToolRegistry.register("snooze_follow_up")
class SnoozeFollowUpTool(BaseTool):
    tool_id = "snooze_follow_up"

    def __init__(self, store: Optional[FollowUpStore] = None) -> None:
        self._store = store

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="snooze_follow_up",
            description=(
                "Snooze an active reminder for exactly 5, 10, or 15 minutes. "
                "Requires explicit approval."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "follow_up_id": {"type": "string"},
                    "minutes": {"type": "integer", "enum": [5, 10, 15]},
                },
                "required": ["follow_up_id", "minutes"],
                "additionalProperties": False,
            },
            category="proactive",
            requires_confirmation=True,
            required_capabilities=["schedule:create"],
        )

    def execute(self, **params: Any) -> ToolResult:
        follow_up_id = params.get("follow_up_id", "")
        minutes = params.get("minutes")
        if not isinstance(follow_up_id, str) or not follow_up_id.strip():
            return ToolResult(
                tool_name=self.spec.name,
                content="follow_up_id is required",
                success=False,
            )
        if isinstance(minutes, bool) or not isinstance(minutes, int):
            return ToolResult(
                tool_name=self.spec.name,
                content="minutes must be 5, 10, or 15",
                success=False,
            )
        try:
            snoozed = (self._store or get_follow_up_store()).snooze(
                follow_up_id, minutes
            )
        except ValueError as exc:
            return ToolResult(tool_name=self.spec.name, content=str(exc), success=False)
        return ToolResult(
            tool_name=self.spec.name,
            content=(
                f"Follow-up snoozed for {minutes} minutes."
                if snoozed
                else "Active follow-up not found."
            ),
            success=snoozed,
            metadata={
                "follow_up_id": follow_up_id,
                "minutes": minutes,
                "snoozed": snoozed,
            },
        )


__all__ = [
    "CompleteFollowUpTool",
    "CreateFollowUpTool",
    "FollowUpStore",
    "ListFollowUpsTool",
    "SnoozeFollowUpTool",
    "get_follow_up_store",
]
