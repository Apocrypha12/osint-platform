"""Migration: Add status column to targets table."""
import sys
from pathlib import Path
from db import connect


def migrate(db_path: Path | str) -> None:
    """Add status column to targets if it doesn't exist."""
    conn = connect(db_path)
    try:
        # Check if column exists
        cursor = conn.execute("PRAGMA table_info(targets)")
        columns = [row[1] for row in cursor.fetchall()]

        if 'status' not in columns:
            print("Adding status column to targets table...")
            conn.execute("""
                ALTER TABLE targets
                ADD COLUMN status TEXT DEFAULT 'active'
                CHECK (status IN ('active', 'restricted', 'rate_limited', 'not_found', 'deleted'))
            """)
            conn.commit()
            print("Migration complete.")
        else:
            print("Status column already exists.")
    finally:
        conn.close()


if __name__ == "__main__":
    db_path = sys.argv[1] if len(sys.argv) > 1 else "osint.db"
    migrate(Path(db_path))
