"""Dated events. The trail, not the snapshot."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS event(
  id INTEGER PRIMARY KEY, identity_id INTEGER NOT NULL,
  at TEXT NOT NULL, kind TEXT NOT NULL, summary TEXT NOT NULL,
  source TEXT NOT NULL, added_at TEXT NOT NULL,
  UNIQUE(identity_id, at, kind, summary));
CREATE INDEX IF NOT EXISTS idx_event ON event(identity_id, at DESC);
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


def add(identity_id, at, kind, summary, source):
    """Add a dated event. Dedupes on (identity, date, kind, summary)."""
    with db() as c:
        c.execute("INSERT OR IGNORE INTO event(identity_id,at,kind,summary,"
                  "source,added_at) VALUES(?,?,?,?,?,?)",
                  (identity_id, at, kind, summary, source,
                   datetime.now(timezone.utc).isoformat(timespec="seconds")))


def render(identity_id):
    """Render timeline as markdown."""
    with db() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM event WHERE identity_id=? ORDER BY at DESC",
            (identity_id,))]
    if not rows:
        return "_no dated events_"
    return "\n".join(f"- **{r['at']}** [{r['kind']}] {r['summary']} "
                     f"_({r['source']})_" for r in rows)
