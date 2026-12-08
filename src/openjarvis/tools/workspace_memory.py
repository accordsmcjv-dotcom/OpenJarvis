"""Local-first workspace memory for drawings, site visits, and priorities."""

from __future__ import annotations

import base64
import binascii
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openjarvis.core.paths import get_config_dir

_MAX_DRAWING_BYTES = 1_500_000
_MAX_TEXT = 20_000


def _timestamp(value: str, field: str, *, optional: bool = False) -> str | None:
    if optional and not value:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 datetime with timezone")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid ISO-8601 datetime") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone offset")
    return parsed.astimezone(timezone.utc).isoformat()


def _clean_text(value: str, field: str, *, required: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    result = value.strip()
    if required and not result:
        raise ValueError(f"{field} is required")
    if len(result) > _MAX_TEXT:
        raise ValueError(f"{field} exceeds {_MAX_TEXT} characters")
    return result


class WorkspaceMemoryStore:
    """SQLite-backed private workspace records stored on the local server."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "workspace_memory.db")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS drawings (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
                image_data TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS site_visits (
                id TEXT PRIMARY KEY, site_name TEXT NOT NULL, visited_at TEXT NOT NULL,
                contact TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL,
                notes TEXT NOT NULL, next_action TEXT NOT NULL, follow_up_at TEXT,
                latitude REAL, longitude REAL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS priority_items (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, details TEXT NOT NULL,
                due_at TEXT, importance INTEGER NOT NULL, urgency INTEGER NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL, completed_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_site_visits_date
                ON site_visits(visited_at);
            CREATE INDEX IF NOT EXISTS idx_priority_status
                ON priority_items(status);
            """
        )
        self._conn.commit()

    def save_drawing(
        self, title: str, description: str, image_data: str
    ) -> dict[str, Any]:
        title = _clean_text(title, "title", required=True)
        description = _clean_text(description, "description")
        prefixes = (
            "data:image/png;base64,",
            "data:image/jpeg;base64,",
            "data:image/webp;base64,",
        )
        if not isinstance(image_data, str) or not image_data.startswith(prefixes):
            raise ValueError("drawing must be a PNG, JPEG, or WebP data URL")
        encoded = image_data.split(",", 1)[1]
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("drawing image data is invalid") from exc
        if not raw or len(raw) > _MAX_DRAWING_BYTES:
            raise ValueError("drawing image must be between 1 byte and 1.5 MB")
        item = {
            "id": uuid.uuid4().hex[:12],
            "title": title,
            "description": description,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._conn.execute(
            "INSERT INTO drawings VALUES (?, ?, ?, ?, ?)",
            (item["id"], title, description, image_data, item["created_at"]),
        )
        self._conn.commit()
        return item

    def list_drawings(self, limit: int = 30) -> list[dict[str, Any]]:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        rows = self._conn.execute(
            """
            SELECT id,title,description,created_at
            FROM drawings ORDER BY created_at DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_drawing(self, drawing_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM drawings WHERE id=?", (drawing_id,)
        ).fetchone()
        return dict(row) if row else None

    def delete_drawing(self, drawing_id: str) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM drawings WHERE id=?", (drawing_id,)
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def create_site_visit(
        self,
        site_name: str,
        visited_at: str,
        *,
        contact: str = "",
        phone: str = "",
        address: str = "",
        notes: str = "",
        next_action: str = "",
        follow_up_at: str = "",
        latitude: float | None = None,
        longitude: float | None = None,
    ) -> dict[str, Any]:
        site_name = _clean_text(site_name, "site_name", required=True)
        visited = _timestamp(visited_at, "visited_at")
        follow_up = _timestamp(
            follow_up_at, "follow_up_at", optional=True
        )
        if (latitude is None) != (longitude is None):
            raise ValueError("latitude and longitude must be supplied together")
        if latitude is not None and not (
            -90 <= latitude <= 90 and -180 <= longitude <= 180
        ):
            raise ValueError("coordinates are out of range")
        item = {
            "id": uuid.uuid4().hex[:12],
            "site_name": site_name,
            "visited_at": visited,
            "contact": _clean_text(contact, "contact"),
            "phone": _clean_text(phone, "phone"),
            "address": _clean_text(address, "address"),
            "notes": _clean_text(notes, "notes"),
            "next_action": _clean_text(next_action, "next_action"),
            "follow_up_at": follow_up,
            "latitude": latitude,
            "longitude": longitude,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._conn.execute(
            """
            INSERT INTO site_visits (
                id,site_name,visited_at,contact,phone,address,notes,next_action,
                follow_up_at,latitude,longitude,created_at
            ) VALUES (
                :id,:site_name,:visited_at,:contact,:phone,:address,:notes,
                :next_action,:follow_up_at,:latitude,:longitude,:created_at
            )
            """,
            item,
        )
        self._conn.commit()
        return item

    def list_site_visits(self, limit: int = 50) -> list[dict[str, Any]]:
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        rows = self._conn.execute(
            "SELECT * FROM site_visits ORDER BY visited_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def _priority_score(
        importance: int, urgency: int, due_at: str | None
    ) -> int:
        score = importance * 10 + urgency * 10
        if due_at:
            due = datetime.fromisoformat(due_at)
            now = datetime.now(timezone.utc)
            hours = (due - now).total_seconds() / 3600
            if hours < 0:
                score += 20
            elif hours <= 24:
                score += 15
            elif hours <= 72:
                score += 8
        return min(100, score)

    def create_priority(
        self,
        title: str,
        *,
        details: str = "",
        due_at: str = "",
        importance: int = 3,
        urgency: int = 3,
    ) -> dict[str, Any]:
        title = _clean_text(title, "title", required=True)
        details = _clean_text(details, "details")
        if (
            not isinstance(importance, int)
            or isinstance(importance, bool)
            or not 1 <= importance <= 5
        ):
            raise ValueError("importance must be between 1 and 5")
        if (
            not isinstance(urgency, int)
            or isinstance(urgency, bool)
            or not 1 <= urgency <= 5
        ):
            raise ValueError("urgency must be between 1 and 5")
        due = _timestamp(due_at, "due_at", optional=True)
        item = {
            "id": uuid.uuid4().hex[:12],
            "title": title,
            "details": details,
            "due_at": due,
            "importance": importance,
            "urgency": urgency,
            "score": self._priority_score(importance, urgency, due),
            "status": "active",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "completed_at": None,
        }
        self._conn.execute(
            """
            INSERT INTO priority_items (
                id,title,details,due_at,importance,urgency,status,created_at,
                completed_at
            ) VALUES (
                :id,:title,:details,:due_at,:importance,:urgency,:status,
                :created_at,:completed_at
            )
            """,
            item,
        )
        self._conn.commit()
        return item

    def list_priorities(
        self, status: str = "active", limit: int = 50
    ) -> list[dict[str, Any]]:
        if status not in {"active", "completed", "all"}:
            raise ValueError("status must be active, completed, or all")
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= 100
        ):
            raise ValueError("limit must be between 1 and 100")
        query = "SELECT * FROM priority_items"
        params: list[Any] = []
        if status != "all":
            query += " WHERE status=?"
            params.append(status)
        rows = self._conn.execute(query, params).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            if item["status"] == "active":
                item["score"] = self._priority_score(
                    item["importance"], item["urgency"], item["due_at"]
                )
            else:
                item["score"] = (
                    item["importance"] * 10 + item["urgency"] * 10
                )
            items.append(item)
        items.sort(
            key=lambda item: (-item["score"], item["due_at"] or "9999")
        )
        return items[:limit]

    def complete_priority(self, item_id: str) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE priority_items SET status='completed', completed_at=?
            WHERE id=? AND status='active'
            """,
            (datetime.now(timezone.utc).isoformat(), item_id),
        )
        self._conn.commit()
        return cursor.rowcount == 1

    def close(self) -> None:
        self._conn.close()


_default_store: WorkspaceMemoryStore | None = None


def get_workspace_memory_store() -> WorkspaceMemoryStore:
    global _default_store
    if _default_store is None:
        _default_store = WorkspaceMemoryStore()
    return _default_store


__all__ = ["WorkspaceMemoryStore", "get_workspace_memory_store"]
