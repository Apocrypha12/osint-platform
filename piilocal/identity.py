"""Identity management and search. The key ladder."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS identity(
  id INTEGER PRIMARY KEY,
  full_name TEXT, ssn TEXT, dob TEXT,
  phone TEXT, email TEXT,
  addr1 TEXT, city TEXT, state TEXT, zip TEXT,
  source TEXT, created_at TEXT,
  UNIQUE(ssn, phone, email));
CREATE INDEX IF NOT EXISTS idx_identity_name ON identity(full_name);
CREATE INDEX IF NOT EXISTS idx_identity_email ON identity(email);
CREATE INDEX IF NOT EXISTS idx_identity_phone ON identity(phone);
"""


def _path():
    return os.environ.get("PII_DB", "pii.sqlite3")


@contextmanager
def db():
    c = sqlite3.connect(_path())
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with db() as c:
        c.executescript(SCHEMA)


def upsert(data, source="manual"):
    """Create or update identity. Returns identity_id."""
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO identity("
            "full_name,ssn,dob,phone,email,addr1,city,state,zip,source,created_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (data.get("full_name"), data.get("ssn"), data.get("dob"),
             data.get("phone"), data.get("email"),
             data.get("addr1"), data.get("city"), data.get("state"),
             data.get("zip"), source, stamp))
        return c.execute("SELECT last_insert_rowid()").fetchone()[0]


def search(term, limit=50):
    """Free-text search over identity fields."""
    like = f"%{term}%"
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM identity WHERE full_name LIKE ? OR email LIKE ?"
            " OR ssn LIKE ? OR addr1 LIKE ? OR phone LIKE ? LIMIT ?",
            (like, like, like, like, like, limit))]


def get(identity_id):
    """Fetch identity by ID."""
    with db() as c:
        r = c.execute("SELECT * FROM identity WHERE id=?",
                      (identity_id,)).fetchone()
        return dict(r) if r else None
