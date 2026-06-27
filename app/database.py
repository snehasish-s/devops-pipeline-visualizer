"""
Database Module — SQLite Operations
====================================
Handles SQLite database initialization, connection management,
and CRUD operations for pipeline events.

Uses a shared-cache URI for in-memory databases (testing) so that
all connections see the same tables. File-based databases work as
normal for production.
"""

import sqlite3
import os

# Module-level connection holder for in-memory shared-cache mode.
# Keeps at least one connection alive so the shared DB isn't garbage-collected.
_keeper_conn = None


def get_db_connection(app):
    """
    Create a new SQLite connection with Row factory.
    
    For in-memory databases (testing), uses a URI with shared cache
    so every connection sees the same schema and data.
    
    Args:
        app: Flask application instance
    
    Returns:
        sqlite3.Connection: Database connection with Row factory
    """
    db_path = app.config["DATABASE"]

    if db_path == ":memory:":
        # Shared-cache URI: all connections share one in-memory DB
        conn = sqlite3.connect(
            "file:devops_test_db?mode=memory&cache=shared",
            uri=True,
        )
    else:
        # Increase timeout so gunicorn workers wait for each other during boot
        conn = sqlite3.connect(db_path, timeout=20)
        try:
            conn.execute("PRAGMA journal_mode=WAL")  # Better concurrent read perf
        except sqlite3.OperationalError:
            pass  # Ignore if another worker has temporarily locked the DB to set WAL mode

    conn.row_factory = sqlite3.Row
    return conn


def init_db(app):
    """
    Initialize the database schema.
    Creates the events table if it doesn't exist.
    
    For in-memory shared-cache databases, keeps a module-level
    'keeper' connection open so the DB persists across calls.
    
    Args:
        app: Flask application instance
    """
    global _keeper_conn

    conn = get_db_connection(app)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            repo_name TEXT NOT NULL,
            branch TEXT DEFAULT '',
            author TEXT DEFAULT '',
            commit_message TEXT DEFAULT '',
            timestamp TEXT NOT NULL,
            status TEXT DEFAULT 'success',
            payload_json TEXT DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    # For in-memory mode, keep this connection alive
    if app.config["DATABASE"] == ":memory:":
        _keeper_conn = conn
    else:
        conn.close()


def insert_event(app, event_data):
    """
    Insert a parsed event into the database.
    
    Args:
        app: Flask application instance
        event_data (dict): Parsed event data with keys:
            event_type, repo_name, branch, author,
            commit_message, timestamp, status, payload_json
    
    Returns:
        int: The ID of the inserted row
    """
    conn = get_db_connection(app)
    cursor = conn.execute(
        """
        INSERT INTO events (event_type, repo_name, branch, author,
                            commit_message, timestamp, status, payload_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event_data.get("event_type", "unknown"),
            event_data.get("repo_name", "unknown"),
            event_data.get("branch", ""),
            event_data.get("author", ""),
            event_data.get("commit_message", ""),
            event_data.get("timestamp", ""),
            event_data.get("status", "success"),
            event_data.get("payload_json", "{}"),
        ),
    )
    conn.commit()
    event_id = cursor.lastrowid
    conn.close()
    return event_id


def get_all_events(app, limit=100):
    """
    Retrieve the most recent events, ordered by newest first.
    
    Args:
        app: Flask application instance
        limit (int): Maximum number of events to return
    
    Returns:
        list[dict]: List of event dictionaries
    """
    conn = get_db_connection(app)
    rows = conn.execute(
        "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_event_stats(app):
    """
    Get aggregate statistics for the dashboard cards.
    
    Args:
        app: Flask application instance
    
    Returns:
        dict: Stats with keys: total, pushes, pull_requests, deployments
    """
    conn = get_db_connection(app)
    
    total = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    pushes = conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'push'"
    ).fetchone()[0]
    pull_requests = conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'pull_request'"
    ).fetchone()[0]
    deployments = conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'deployment'"
    ).fetchone()[0]
    
    conn.close()
    
    return {
        "total": total,
        "pushes": pushes,
        "pull_requests": pull_requests,
        "deployments": deployments,
    }
