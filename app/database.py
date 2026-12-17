import logging
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Flask, current_app, g

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now'))
);
"""


def get_db() -> sqlite3.Connection:
    """Return a per-request SQLite connection stored on Flask's `g` object."""
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def close_db(exception: Optional[BaseException] = None) -> None:
    """Close the per-request SQLite connection if one was opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app: Flask) -> None:
    """Ensure the database directory and `tasks` table exist."""
    db_path = app.config["DATABASE_PATH"]
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    logger.info("Initialized SQLite database at %s", db_path)


def check_db_health() -> bool:
    """Execute a lightweight query to verify SQLite connectivity."""
    db = get_db()
    db.execute("SELECT 1").fetchone()
    return True


def list_tasks() -> List[Dict[str, Any]]:
    """Return all tasks ordered with pending items first, then newest first."""
    db = get_db()
    rows = db.execute(
        """
        SELECT id, title, completed, created_at
        FROM tasks
        ORDER BY completed ASC, id DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def create_task(title: str) -> int:
    """Insert a new task using a parameterized query and return its ID."""
    db = get_db()
    cursor = db.execute(
        "INSERT INTO tasks (title, completed) VALUES (?, 0)",
        (title,),
    )
    db.commit()
    return int(cursor.lastrowid)


def toggle_task(task_id: int) -> Optional[bool]:
    """Toggle a task's completion status. Returns new completed state, or None if missing."""
    db = get_db()
    row = db.execute(
        "SELECT id, completed FROM tasks WHERE id = ?",
        (task_id,),
    ).fetchone()
    if row is None:
        return None

    new_state = 0 if row["completed"] else 1
    db.execute(
        "UPDATE tasks SET completed = ? WHERE id = ?",
        (new_state, task_id),
    )
    db.commit()
    return bool(new_state)


def delete_task(task_id: int) -> bool:
    """Delete a task by ID. Returns True if a row was deleted, False otherwise."""
    db = get_db()
    cursor = db.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,),
    )
    db.commit()
    return cursor.rowcount > 0
