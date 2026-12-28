"""Saves tickets in a SQLite database file."""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


def connect():
    """Open the database and create the tickets table if it is missing."""
    conn = sqlite3.connect(os.getenv("TICKETS_DB", "tickets.db"))
    conn.row_factory = sqlite3.Row  # lets us read columns by name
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
    return conn


def create_ticket(message, category, department):
    """Save a new ticket and return it."""
    created_at = datetime.now(timezone.utc).isoformat()
    with closing(connect()) as conn:
        cursor = conn.execute(
            "INSERT INTO tickets (message, category, department, status, created_at)"
            " VALUES (?, ?, ?, 'open', ?)",
            (message, category, department, created_at),
        )
        conn.commit()
        ticket_id = cursor.lastrowid
    return get_ticket(ticket_id)


def get_ticket(ticket_id):
    """Return one ticket, or None if it does not exist."""
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
    return dict(row) if row else None


def list_tickets(status=None):
    """Return all tickets, newest first. Can be filtered by status."""
    query = "SELECT * FROM tickets"
    values = ()
    if status:
        query += " WHERE status = ?"
        values = (status,)
    with closing(connect()) as conn:
        rows = conn.execute(query + " ORDER BY id DESC", values).fetchall()
    return [dict(row) for row in rows]


def update_status(ticket_id, status):
    """Change a ticket's status. Returns None if it does not exist."""
    with closing(connect()) as conn:
        conn.execute(
            "UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id)
        )
        conn.commit()
    return get_ticket(ticket_id)
