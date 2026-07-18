"""SQLite-backed persistence for users, run ownership, and the audit log.

This is a SEPARATE database file from LangGraph's own checkpoint store
(`settings.checkpoint_db_path`) — that one holds graph execution state (managed
entirely by `AsyncSqliteSaver`), this one holds application-level concerns: who owns
which run, and what happened when. Keeping them separate means the two persistence
layers can evolve independently — you could swap the checkpointer for Postgres without
touching this file at all.
"""

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from api import settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orchestrator_runs (
    run_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    user_request TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    run_id TEXT,
    event_type TEXT NOT NULL,
    description TEXT NOT NULL,
    metadata TEXT,
    timestamp TEXT NOT NULL
);
"""


@contextmanager
def _connect():
    Path(settings.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(_SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


# --- Users ---


def create_user(email: str, password_hash: str, salt: str) -> str:
    """Create a new user, returning the new user_id."""
    user_id = f"user-{uuid.uuid4().hex[:12]}"
    with _connect() as conn:
        conn.execute(
            "INSERT INTO users (user_id, email, password_hash, salt, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, email, password_hash, salt, datetime.now(timezone.utc).isoformat()),
        )
    return user_id


def get_user_by_email(email: str) -> dict | None:
    """Fetch a user by email."""
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None


# --- Run ownership ---


def register_run(run_id: str, user_id: str, user_request: str) -> None:
    """Record which user owns a newly-started run."""
    with _connect() as conn:
        conn.execute(
            "INSERT INTO orchestrator_runs (run_id, user_id, user_request, created_at) VALUES (?, ?, ?, ?)",
            (run_id, user_id, user_request, datetime.now(timezone.utc).isoformat()),
        )


def get_run_owner(run_id: str) -> str | None:
    """Return the user_id that owns a run, or None if the run is unknown."""
    with _connect() as conn:
        row = conn.execute("SELECT user_id FROM orchestrator_runs WHERE run_id = ?", (run_id,)).fetchone()
        return row["user_id"] if row else None


def list_runs(user_id: str) -> list[dict]:
    """List a user's runs, most recent first (ownership records only — not full state)."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM orchestrator_runs WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
        ).fetchall()
        return [dict(row) for row in rows]


# --- Audit log ---


def log_event(
    user_id: str | None, run_id: str | None, event_type: str, description: str, metadata: dict | None = None
) -> None:
    """Record an audit event. event_type: 'REGISTER' | 'LOGIN' | 'RUN_STARTED' | 'RUN_RESUMED' | 'RUN_COMPLETED'."""
    import json

    with _connect() as conn:
        conn.execute(
            "INSERT INTO audit_log (id, user_id, run_id, event_type, description, metadata, timestamp) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                f"audit-{uuid.uuid4().hex[:12]}",
                user_id,
                run_id,
                event_type,
                description,
                json.dumps(metadata or {}),
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def get_audit_log(user_id: str | None = None, limit: int = 100) -> list[dict]:
    """Fetch recent audit events, optionally scoped to one user."""
    with _connect() as conn:
        if user_id:
            rows = conn.execute(
                "SELECT * FROM audit_log WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?", (user_id, limit)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]
