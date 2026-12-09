"""SQLite persistence for Smart Email Assistant drafts.

This feature stores drafts only. It never sends email or contacts an email
provider, so saving a draft cannot trigger an external side effect.
"""

from __future__ import annotations

import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from openjarvis.core.paths import get_config_dir


@dataclass(frozen=True)
class EmailDraft:
    """A locally stored email draft."""

    id: str
    recipient: str
    subject: str
    body: str
    tone: str
    intent: str
    created_at: str
    updated_at: str


class EmailDraftStore:
    """Thread-safe, feature-owned SQLite store for email drafts."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "email_assistant.db")
        self._db_path = str(db_path)
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            self._db_path, check_same_thread=False, timeout=10.0
        )
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS email_assistant_drafts (
                    id TEXT PRIMARY KEY,
                    recipient TEXT NOT NULL DEFAULT '',
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    tone TEXT NOT NULL DEFAULT 'professional',
                    intent TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._conn.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _to_draft(row: sqlite3.Row) -> EmailDraft:
        return EmailDraft(**dict(row))

    def create(
        self,
        *,
        recipient: str = "",
        subject: str,
        body: str,
        tone: str = "professional",
        intent: str = "",
    ) -> EmailDraft:
        now = self._now()
        draft_id = uuid.uuid4().hex
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO email_assistant_drafts
                    (id, recipient, subject, body, tone, intent, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (draft_id, recipient, subject, body, tone, intent, now, now),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM email_assistant_drafts WHERE id = ?", (draft_id,)
            ).fetchone()
        return self._to_draft(row)

    def get(self, draft_id: str) -> Optional[EmailDraft]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM email_assistant_drafts WHERE id = ?", (draft_id,)
            ).fetchone()
        return self._to_draft(row) if row else None

    def list(self, *, query: str = "", limit: int = 50) -> list[EmailDraft]:
        limit = max(1, min(limit, 100))
        with self._lock:
            if query:
                needle = f"%{query}%"
                rows = self._conn.execute(
                    """
                    SELECT * FROM email_assistant_drafts
                    WHERE recipient LIKE ? OR subject LIKE ?\n                    OR body LIKE ? OR intent LIKE ?
                    ORDER BY updated_at DESC LIMIT ?
                    """,
                    (needle, needle, needle, needle, limit),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM email_assistant_drafts "
                    "ORDER BY updated_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [self._to_draft(row) for row in rows]

    def update(self, draft_id: str, **changes: str) -> Optional[EmailDraft]:
        allowed = {"recipient", "subject", "body", "tone", "intent"}
        values = {key: value for key, value in changes.items() if key in allowed}
        if not values:
            return self.get(draft_id)
        values["updated_at"] = self._now()
        assignments = ", ".join(f"{key} = ?" for key in values)
        with self._lock:
            cursor = self._conn.execute(
                f"UPDATE email_assistant_drafts SET {assignments} WHERE id = ?",
                (*values.values(), draft_id),
            )
            self._conn.commit()
            if cursor.rowcount == 0:
                return None
        return self.get(draft_id)

    def delete(self, draft_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM email_assistant_drafts WHERE id = ?", (draft_id,)
            )
            self._conn.commit()
        return cursor.rowcount > 0

    def close(self) -> None:
        with self._lock:
            self._conn.close()
