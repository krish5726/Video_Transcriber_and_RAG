import sqlite3
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "temp" / "chat_memory.db"


def _get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with _get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id     TEXT NOT NULL,
                role        TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content     TEXT NOT NULL,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chat_task_id
            ON chat_sessions(task_id, id)
        """)
        conn.commit()
    logger.info("Chat memory DB initialised at %s", DB_PATH)


def save_message(task_id: str, role: str, content: str) -> int:
    """Persist one message; returns the new row id."""
    now = datetime.utcnow().isoformat()
    with _get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO chat_sessions (task_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (task_id, role, content, now),
        )
        conn.commit()
        return cur.lastrowid


def get_history(task_id: str, limit: int = 50) -> List[Dict]:
    """Return the last *limit* messages for a task, oldest first."""
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content, created_at
            FROM chat_sessions
            WHERE task_id = ?
            ORDER BY id ASC
            LIMIT ?
            """,
            (task_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def get_recent_messages(task_id: str, last_n: int = 6) -> List[Dict[str, str]]:
    """
    Return the most-recent *last_n* messages as plain dicts suitable for
    passing as conversation history to the LLM.
    """
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content
            FROM chat_sessions
            WHERE task_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (task_id, last_n),
        ).fetchall()
    # Reverse so oldest is first
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def clear_history(task_id: str) -> int:
    """Delete all messages for a task; returns the number of rows deleted."""
    with _get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM chat_sessions WHERE task_id = ?", (task_id,)
        )
        conn.commit()
        return cur.rowcount


# Initialise on import
init_db()
