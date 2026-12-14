"""Local risk register with transparent checklist-based mistake detection.

Only plans explicitly submitted by the user are evaluated. No chat scraping,
background monitoring, model training, or automatic actions are performed.
"""

from __future__ import annotations

import sqlite3
import time
import uuid
from pathlib import Path

_CHECKS = (
    ("owner", "जबाबदार व्यक्ती निश्चित नाही", "medium"),
    ("deadline", "अंतिम तारीख किंवा वेळ दिलेली नाही", "medium"),
    ("budget", "खर्च किंवा बजेट तपासलेले नाही", "medium"),
    ("dependencies", "आवश्यक अवलंबित्व/पूर्वअटी तपासलेल्या नाहीत", "high"),
    ("backup_plan", "पर्यायी किंवा बॅकअप योजना नाही", "high"),
    ("confirmation", "महत्त्वाची माहिती/परवानगी पुष्टी केलेली नाही", "high"),
)


class RiskStore:
    """Owns an isolated SQLite risk register."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS risk_assessments (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, details TEXT NOT NULL,
                likelihood INTEGER NOT NULL CHECK(likelihood BETWEEN 1 AND 5),
                impact INTEGER NOT NULL CHECK(impact BETWEEN 1 AND 5),
                owner TEXT NOT NULL DEFAULT '', deadline TEXT NOT NULL DEFAULT '',
                budget TEXT NOT NULL DEFAULT '', dependencies TEXT NOT NULL DEFAULT '',
                backup_plan TEXT NOT NULL DEFAULT '',
                confirmation TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'open',
                created_at REAL NOT NULL, updated_at REAL NOT NULL
            )""")
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_risk_created "
                "ON risk_assessments(created_at DESC)"
            )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _evaluate(row: dict) -> dict:
        likelihood, impact = int(row["likelihood"]), int(row["impact"])
        score = likelihood * impact
        if score >= 20:
            level = "critical"
        elif score >= 12:
            level = "high"
        elif score >= 6:
            level = "medium"
        else:
            level = "low"
        omissions = [
            {"field": key, "message": message, "severity": severity}
            for key, message, severity in _CHECKS
            if not str(row.get(key, "")).strip()
        ]
        if len(omissions) >= 4 and level in ("low", "medium"):
            level = "high"
        return {
            **row,
            "risk_score": score,
            "risk_level": level,
            "omissions": omissions,
            "mistake_count": len(omissions),
            "recommendations": [item["message"] for item in omissions],
        }

    def create(
        self,
        *,
        title: str,
        details: str = "",
        likelihood: int = 3,
        impact: int = 3,
        owner: str = "",
        deadline: str = "",
        budget: str = "",
        dependencies: str = "",
        backup_plan: str = "",
        confirmation: str = "",
    ) -> dict:
        title, details = title.strip(), details.strip()
        if not title or len(title) > 160:
            raise ValueError("title must contain 1 to 160 characters")
        if len(details) > 2000:
            raise ValueError("details must be at most 2000 characters")
        if (
            isinstance(likelihood, bool)
            or not isinstance(likelihood, int)
            or not 1 <= likelihood <= 5
        ):
            raise ValueError("likelihood must be an integer from 1 to 5")
        if (
            isinstance(impact, bool)
            or not isinstance(impact, int)
            or not 1 <= impact <= 5
        ):
            raise ValueError("impact must be an integer from 1 to 5")
        values = {
            k: str(v or "").strip()
            for k, v in {
                "owner": owner,
                "deadline": deadline,
                "budget": budget,
                "dependencies": dependencies,
                "backup_plan": backup_plan,
                "confirmation": confirmation,
            }.items()
        }
        if any(len(v) > 300 for v in values.values()):
            raise ValueError("checklist fields must be at most 300 characters")
        now, item_id = time.time(), uuid.uuid4().hex
        with self._connect() as db:
            db.execute(
                """INSERT INTO risk_assessments
                (id,title,details,likelihood,impact,owner,deadline,budget,dependencies,
                 backup_plan,confirmation,status,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,'open',?,?)""",
                (
                    item_id,
                    title,
                    details,
                    likelihood,
                    impact,
                    values["owner"],
                    values["deadline"],
                    values["budget"],
                    values["dependencies"],
                    values["backup_plan"],
                    values["confirmation"],
                    now,
                    now,
                ),
            )
        return self.get(item_id)

    def get(self, item_id: str) -> dict | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM risk_assessments WHERE id=?", (item_id,)
            ).fetchone()
        return self._evaluate(dict(row)) if row else None

    def list(self, status: str = "all", limit: int = 100) -> list[dict]:
        if status not in ("all", "open", "reviewed", "resolved"):
            raise ValueError("status must be all, open, reviewed, or resolved")
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 200
        ):
            raise ValueError("limit must be between 1 and 200")
        query = "SELECT * FROM risk_assessments"
        params: tuple = ()
        if status != "all":
            query += " WHERE status=?"
            params = (status,)
        query += " ORDER BY created_at DESC, id DESC LIMIT ?"
        with self._connect() as db:
            rows = db.execute(query, (*params, limit)).fetchall()
        return [self._evaluate(dict(row)) for row in rows]

    def set_status(self, item_id: str, status: str) -> bool:
        if status not in ("open", "reviewed", "resolved"):
            raise ValueError("invalid status")
        with self._connect() as db:
            cur = db.execute(
                "UPDATE risk_assessments SET status=?, updated_at=? WHERE id=?",
                (status, time.time(), item_id),
            )
        return cur.rowcount > 0

    def delete(self, item_id: str) -> bool:
        with self._connect() as db:
            cur = db.execute("DELETE FROM risk_assessments WHERE id=?", (item_id,))
        return cur.rowcount > 0

    def clear(self) -> int:
        with self._connect() as db:
            cur = db.execute("DELETE FROM risk_assessments")
        return cur.rowcount
