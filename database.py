"""Database layer for StudySprint, using Python's built-in sqlite3."""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_NAME = Path(__file__).resolve().parent / "studysprint.db"

logger = logging.getLogger(__name__)


@contextmanager
def get_connection():
    """Open a connection; commit on success, roll back on error, always close."""
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create the database file and the tasks table if they don't exist.

    Returns True on success, False on failure.
    """
    try:
        with get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    title       TEXT NOT NULL,
                    subject     TEXT NOT NULL,
                    description TEXT,
                    deadline    TEXT NOT NULL,
                    priority    TEXT NOT NULL,
                    status      TEXT DEFAULT 'Pending',
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        return True
    except sqlite3.Error as e:
        logger.error("Failed to initialize database: %s", e)
        return False


def add_task(title, subject, deadline, priority, description=None):
    """Insert a new task.

    Returns the new task's id, or None if the insert failed.
    """
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (title, subject, description, deadline, priority)
                VALUES (?, ?, ?, ?, ?)
                """,
                (title, subject, description, deadline, priority),
            )
            return cursor.lastrowid
    except sqlite3.Error as e:
        logger.error("Failed to add task: %s", e)
        return None


def get_tasks():
    """Retrieve all tasks as a list of dicts (empty list on failure)."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks ORDER BY deadline ASC, id ASC"
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        logger.error("Failed to retrieve tasks: %s", e)
        return []


def update_task_status(task_id, status="Completed"):
    """Mark a task as completed (or set another status).

    Returns True if a task was updated, False otherwise.
    """
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                "UPDATE tasks SET status = ? WHERE id = ?",
                (status, task_id),
            )
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        logger.error("Failed to update task %s: %s", task_id, e)
        return False


def delete_task(task_id):
    """Delete a task.

    Returns True if a task was deleted, False otherwise.
    """
    try:
        with get_connection() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        logger.error("Failed to delete task %s: %s", task_id, e)
        return False


if __name__ == "__main__":
    init_db()
