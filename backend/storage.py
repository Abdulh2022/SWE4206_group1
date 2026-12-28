"""Saves tickets in a SQLite database file."""

import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "tickets.db"


@contextmanager
def connection():
    """Close the connection even if schema creation or commit fails."""
    path = Path(os.environ.get("TICKETS_DB") or DEFAULT_DB)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise sqlite3.OperationalError("Cannot create ticket directory") from exc
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                category TEXT NOT NULL,
                department TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        yield conn


def _find_ticket(conn, ticket_id):
    row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row else None


def create_ticket(message, category, department):
    """Save a new ticket and return it."""
    created_at = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        cursor = conn.execute(
            "INSERT INTO tickets (message, category, department, status, created_at)"
            " VALUES (?, ?, ?, 'open', ?)",
            (message, category, department, created_at),
        )
        return _find_ticket(conn, cursor.lastrowid)


def get_ticket(ticket_id):
    """Return one ticket, or None if it does not exist."""
    with connection() as conn:
        return _find_ticket(conn, ticket_id)


def list_tickets(status=None):
    """Return all tickets, newest first. Can be filtered by status."""
    query = "SELECT * FROM tickets"
    values = ()
    if status:
        query += " WHERE status = ?"
        values = (status,)
    with connection() as conn:
        rows = conn.execute(query + " ORDER BY id DESC", values).fetchall()
    return [dict(row) for row in rows]


def update_status(ticket_id, status):
    """Change a ticket's status. Returns None if it does not exist."""
    with connection() as conn:
        conn.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id))
        return _find_ticket(conn, ticket_id)
