from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

from .settings import settings


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


class _ConnectionAdapter:
    def __init__(self, conn: Any, is_postgres: bool) -> None:
        self.conn = conn
        self.is_postgres = is_postgres

    def execute(self, sql: str, params: tuple | list = ()) -> Any:
        return self.conn.execute(self._sql(sql), params)

    def executescript(self, script: str) -> None:
        if not self.is_postgres:
            self.conn.executescript(script)
            return
        for statement in script.split(";"):
            cleaned = statement.strip()
            if cleaned:
                self.conn.execute(cleaned)

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.is_postgres else sql


class Database:
    def __init__(self, path: str | Path | None = None, database_url: str | None = None) -> None:
        self.database_url = database_url
        self.is_postgres = bool(database_url)
        self.path = Path(path) if path else None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.init()

    @contextmanager
    def connect(self) -> Iterator[_ConnectionAdapter]:
        if self.is_postgres:
            import psycopg
            from psycopg.rows import dict_row

            conn = psycopg.connect(self.database_url, row_factory=dict_row)
        else:
            if self.path is None:
                raise RuntimeError("SQLite database path is not configured.")
            conn = sqlite3.connect(self.path)
            conn.row_factory = sqlite3.Row
        try:
            yield _ConnectionAdapter(conn, self.is_postgres)
            conn.commit()
        finally:
            conn.close()

    def init(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS baselines (
                    user_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS decisions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS decision_outcomes (
                    decision_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(decision_id) REFERENCES decisions(id),
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS trajectories (
                    id TEXT PRIMARY KEY,
                    decision_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(decision_id) REFERENCES decisions(id),
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def create_user(self, name: str, email: str, password_hash: str) -> dict:
        user = {
            "id": str(uuid.uuid4()),
            "name": name,
            "email": email.lower(),
            "created_at": now_iso(),
        }
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO users (id, name, email, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                (user["id"], user["name"], user["email"], password_hash, user["created_at"]),
            )
        self.audit(user["id"], "signup", "User created Regret OS account")
        return user

    def get_user_by_email(self, email: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
        return dict(row) if row else None

    def get_user(self, user_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT id, name, email, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def save_baseline(self, user_id: str, baseline: dict[str, Any]) -> dict:
        updated_at = now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO baselines (user_id, payload, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET payload=excluded.payload, updated_at=excluded.updated_at
                """,
                (user_id, json.dumps(baseline), updated_at),
            )
        self.audit(user_id, "save_baseline", "Baseline updated")
        return {**baseline, "updated_at": updated_at}

    def get_baseline(self, user_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT payload, updated_at FROM baselines WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return None
        payload = json.loads(row["payload"])
        payload["updated_at"] = row["updated_at"]
        return payload

    def create_decision(self, user_id: str, decision: dict[str, Any]) -> dict:
        item = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "payload": decision,
            "created_at": now_iso(),
        }
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO decisions (id, user_id, payload, created_at) VALUES (?, ?, ?, ?)",
                (item["id"], user_id, json.dumps(decision), item["created_at"]),
            )
        self.audit(user_id, "save_decision", decision.get("title", "Decision saved"))
        return {"id": item["id"], **decision, "created_at": item["created_at"]}

    def list_decisions(self, user_id: str, limit: int = 20) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT d.id, d.payload, d.created_at, o.payload AS outcome_payload, o.updated_at AS outcome_updated_at
                FROM decisions d
                LEFT JOIN decision_outcomes o ON o.decision_id = d.id
                WHERE d.user_id = ?
                ORDER BY d.created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        decisions = []
        for row in rows:
            item = {"id": row["id"], **json.loads(row["payload"]), "created_at": row["created_at"]}
            if row["outcome_payload"]:
                item["outcome"] = {
                    **json.loads(row["outcome_payload"]),
                    "updated_at": row["outcome_updated_at"],
                }
            decisions.append(item)
        return decisions

    def save_outcome(self, user_id: str, decision_id: str, outcome: dict[str, Any]) -> dict | None:
        with self.connect() as conn:
            decision = conn.execute(
                "SELECT id FROM decisions WHERE id = ? AND user_id = ?",
                (decision_id, user_id),
            ).fetchone()
            if not decision:
                return None
            existing = conn.execute(
                "SELECT created_at FROM decision_outcomes WHERE decision_id = ? AND user_id = ?",
                (decision_id, user_id),
            ).fetchone()
            timestamp = now_iso()
            created_at = existing["created_at"] if existing else timestamp
            conn.execute(
                """
                INSERT INTO decision_outcomes (decision_id, user_id, payload, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(decision_id) DO UPDATE SET payload=excluded.payload, updated_at=excluded.updated_at
                """,
                (decision_id, user_id, json.dumps(outcome), created_at, timestamp),
            )
        self.audit(
            user_id,
            "record_outcome",
            f"Outcome recorded for decision {decision_id}: regret {outcome.get('regret_level')}/10",
        )
        return {**outcome, "decision_id": decision_id, "created_at": created_at, "updated_at": timestamp}

    def list_outcomes(self, user_id: str, limit: int = 500) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT decision_id, payload, created_at, updated_at
                FROM decision_outcomes
                WHERE user_id = ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [
            {
                "decision_id": row["decision_id"],
                **json.loads(row["payload"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]

    def get_similar_decisions(
        self,
        user_id: str,
        decision_text: str,
        limit: int = 5,
        exclude_decision_id: str | None = None,
    ) -> list[dict]:
        words = {word.lower().strip(".,!?") for word in decision_text.split() if len(word) > 3}
        scored = []
        for item in self.list_decisions(user_id, limit=50):
            if exclude_decision_id and item["id"] == exclude_decision_id:
                continue
            haystack = f"{item.get('title', '')} {item.get('description', '')}".lower()
            score = sum(1 for word in words if word in haystack)
            if score:
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in scored[:limit]]

    def save_trajectory(self, user_id: str, decision_id: str, payload: dict[str, Any]) -> dict:
        item = {
            "id": str(uuid.uuid4()),
            "decision_id": decision_id,
            "user_id": user_id,
            "payload": payload,
            "created_at": now_iso(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO trajectories (id, decision_id, user_id, payload, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (item["id"], decision_id, user_id, json.dumps(payload), item["created_at"]),
            )
        self.audit(user_id, "save_trajectory", f"Trajectory saved for decision {decision_id}")
        return {"id": item["id"], "decision_id": decision_id, **payload, "created_at": item["created_at"]}

    def list_trajectories(self, user_id: str, limit: int = 10) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, decision_id, payload, created_at FROM trajectories
                WHERE user_id = ? ORDER BY created_at DESC LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "decision_id": row["decision_id"],
                **json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def audit(self, user_id: str | None, action: str, detail: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (id, user_id, action, detail, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), user_id, action, detail, now_iso()),
            )

    def list_audit(self, user_id: str, limit: int = 30) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT action, detail, created_at FROM audit_log
                WHERE user_id = ? ORDER BY created_at DESC LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def export_user_data(self, user_id: str) -> dict:
        user = self.get_user(user_id)
        if not user:
            return {}
        return {
            "user": user,
            "baseline": self.get_baseline(user_id),
            "decisions": self.list_decisions(user_id, limit=500),
            "outcomes": self.list_outcomes(user_id, limit=500),
            "trajectories": self.list_trajectories(user_id, limit=500),
            "audit": self.list_audit(user_id, limit=500),
        }

    def delete_user_data(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM trajectories WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM decision_outcomes WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM decisions WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM baselines WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM audit_log WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))


_db: Database | None = None


def get_db() -> Database:
    global _db
    if _db is None:
        _db = Database(settings.db_path, database_url=settings.database_url)
    return _db
