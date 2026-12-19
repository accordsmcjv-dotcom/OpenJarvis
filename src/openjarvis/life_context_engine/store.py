"""Private SQLite store for explicitly saved life-context entries.

The engine never reads chat history or collects device/location data. Callers
must explicitly submit each context entry.
"""

from __future__ import annotations

import sqlite3
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class LifeContext:
    id: str
    category: str
    title: str
    content: str
    source: str
    created_at: float
    expires_at: float | None


class LifeContextStore:
    """Owns a dedicated database for user-submitted life-context entries."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS life_context_entries (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    expires_at REAL
                )"""
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_life_context_category "
                "ON life_context_entries(category, created_at DESC)"
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _from_row(row: sqlite3.Row) -> LifeContext:
        return LifeContext(**dict(row))

    def add(
        self,
        category: str,
        title: str,
        content: str,
        source: str = "",
        expires_at: float | None = None,
    ) -> LifeContext:
        category = category.strip()
        title = title.strip()
        content = content.strip()
        source = source.strip()
        if not category or len(category) > 80:
            raise ValueError("category must contain 1 to 80 characters")
        if not title or len(title) > 160:
            raise ValueError("title must contain 1 to 160 characters")
        if not content or len(content) > 5000:
            raise ValueError("content must contain 1 to 5000 characters")
        if len(source) > 120:
            raise ValueError("source must be at most 120 characters")
        if expires_at is not None and expires_at <= time.time():
            raise ValueError("expires_at must be in the future")
        entry = LifeContext(
            id=uuid.uuid4().hex,
            category=category,
            title=title,
            content=content,
            source=source,
            created_at=time.time(),
            expires_at=expires_at,
        )
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO life_context_entries
                   (id, category, title, content, source, created_at, expires_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                tuple(asdict(entry).values()),
            )
        return entry

    def list_entries(
        self, category: str | None = None, limit: int = 50
    ) -> list[LifeContext]:
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        now = time.time()
        with self._connect() as connection:
            if category:
                rows = connection.execute(
                    """SELECT * FROM life_context_entries
                       WHERE category = ? AND (expires_at IS NULL OR expires_at > ?)
                       ORDER BY created_at DESC LIMIT ?""",
                    (category.strip(), now, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    """SELECT * FROM life_context_entries
                       WHERE expires_at IS NULL OR expires_at > ?
                       ORDER BY created_at DESC LIMIT ?""",
                    (now, limit),
                ).fetchall()
        return [self._from_row(row) for row in rows]

    def search(self, query: str, limit: int = 50) -> list[LifeContext]:
        query = query.strip()
        if not query or len(query) > 200:
            raise ValueError("query must contain 1 to 200 characters")
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        pattern = f"%{query}%"
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT * FROM life_context_entries
                   WHERE (expires_at IS NULL OR expires_at > ?)
                     AND (category LIKE ? OR title LIKE ? OR content LIKE ?)
                   ORDER BY created_at DESC LIMIT ?""",
                (time.time(), pattern, pattern, pattern, limit),
            ).fetchall()
        return [self._from_row(row) for row in rows]

    def delete(self, entry_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM life_context_entries WHERE id = ?", (entry_id,)
            )
            return cursor.rowcount > 0

    def clear(self) -> int:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM life_context_entries")
            return cursor.rowcount
