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
    finally:
        conn.close()


def utcnow_iso() -> str:
    """Current UTC time as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()
