"""Process and host health snapshots with isolated SQLite history."""

from __future__ import annotations

import json
import platform
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil

from openjarvis.core.paths import get_config_dir


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SelfHealthMonitor:
    """Collect truthful local health metrics and persist each explicit check."""

    def __init__(self, db_path: str = "") -> None:
        if not db_path:
            db_path = str(get_config_dir() / "self_health_monitor.sqlite3")
        Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(
            str(Path(db_path).expanduser()), check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._conn:
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS health_checks (
                    id TEXT PRIMARY KEY,
                    checked_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL
                )"""
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_health_checks_checked_at "
                "ON health_checks(checked_at DESC)"
            )

    def collect(self, engine: Any = None) -> dict[str, Any]:
        """Collect current process/host metrics and an optional engine probe."""
        process = psutil.Process()
        cpu_percent = float(psutil.cpu_percent(interval=0.05))
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(str(Path.home()))
        process_memory = process.memory_info().rss
        process_uptime = max(0.0, time.time() - process.create_time())

        engine_status = "not_configured"
        engine_detail = ""
        if engine is not None:
            health = getattr(engine, "health", None)
            if callable(health):
                try:
                    engine_status = "healthy" if bool(health()) else "unhealthy"
                except Exception as exc:\n                    # Record engine probe failures without hiding them.
                    engine_status = "unhealthy"
                    engine_detail = type(exc).__name__
            else:
                engine_status = "unknown"

        warnings: list[str] = []
        critical: list[str] = []
        if cpu_percent >= 90:
            critical.append("cpu")
        elif cpu_percent >= 80:
            warnings.append("cpu")
        if memory.percent >= 95:
            critical.append("memory")
        elif memory.percent >= 85:
            warnings.append("memory")
        if disk.percent >= 98:
            critical.append("disk")
        elif disk.percent >= 90:
            warnings.append("disk")
        if engine_status == "unhealthy":
            critical.append("engine")
        elif engine_status != "healthy":
            warnings.append("engine")

        status = "unhealthy" if critical else "degraded" if warnings else "healthy"
        return {
            "checked_at": _now(),
            "status": status,
            "platform": platform.system().lower(),
            "python_version": platform.python_version(),
            "cpu": {
                "logical_cores": psutil.cpu_count(logical=True) or 0,
                "usage_percent": round(cpu_percent, 2),
            },
            "memory": {
                "total_bytes": int(memory.total),
                "available_bytes": int(memory.available),
                "usage_percent": round(float(memory.percent), 2),
            },
            "disk": {
                "total_bytes": int(disk.total),
                "free_bytes": int(disk.free),
                "usage_percent": round(float(disk.percent), 2),
            },
            "process": {
                "memory_rss_bytes": int(process_memory),
                "uptime_seconds": round(process_uptime, 2),
            },
            "engine": {"status": engine_status, "detail": engine_detail},
            "warnings": warnings,
            "critical": critical,
        }

    def run_check(self, engine: Any = None) -> dict[str, Any]:
        """Collect and persist one health snapshot."""
        snapshot = self.collect(engine=engine)
        check_id = uuid.uuid4().hex
        item = {"id": check_id, **snapshot}
        payload = json.dumps(item, separators=(",", ":"), sort_keys=True)
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO health_checks (id, checked_at, status, payload) "
                "VALUES (?, ?, ?, ?)",
                (check_id, item["checked_at"], item["status"], payload),
            )
        return item

    def latest(self) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM health_checks "
                "ORDER BY checked_at DESC, rowid DESC LIMIT 1"
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def get_check(self, check_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM health_checks WHERE id = ?", (check_id,)
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def list_checks(self, limit: int = 50) -> list[dict[str, Any]]:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM health_checks "
                "ORDER BY checked_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def clear_history(self) -> int:
        with self._lock, self._conn:
            cursor = self._conn.execute("DELETE FROM health_checks")
            return int(cursor.rowcount)

    def close(self) -> None:
        with self._lock:
            self._conn.close()
