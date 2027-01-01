"""Database connection and helpers."""
from __future__ import annotations
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def connect(db_path: Path | str) -> sqlite3.Connection:
    """Open a database connection with row factory."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | str) -> None:
    """Initialize the database schema."""
    schema_path = Path(__file__).parent / "schema.sql"
    conn = connect(db_path)
    try:
        with open(schema_path) as f:
            conn.executescript(f.read())
        conn.commit()
        # Ensure status column exists for existing databases
        _ensure_status_column(conn)
        _ensure_provider_column(conn)
    finally:
        conn.close()


def _ensure_status_column(conn) -> None:
    """Add status column to targets if it doesn't exist (migration for existing databases)."""
    try:
        cursor = conn.execute("PRAGMA table_info(targets)")
        columns = [row[1] for row in cursor.fetchall()]
        if 'status' not in columns:
            conn.execute("""
                ALTER TABLE targets
                ADD COLUMN status TEXT DEFAULT 'active'
                CHECK (status IN ('active', 'restricted', 'rate_limited', 'not_found', 'deleted'))
            """)
            conn.commit()
    except Exception:
        pass  # Column might already exist or table doesn't exist yet


def _ensure_provider_column(conn) -> None:
    columns = [row[1] for row in conn.execute("PRAGMA table_info(targets)")]
    if "provider_override" not in columns:
        conn.execute("ALTER TABLE targets ADD COLUMN provider_override TEXT")
        conn.commit()


def utcnow_iso() -> str:
    """Current UTC time as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()
