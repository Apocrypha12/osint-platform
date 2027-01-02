"""Age out the store. A local PII cache is a liability with a clock."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone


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


def purge(days=180, dry_run=False):
    """Delete field values, raw hits, and events older than `days`.

    Identity shells survive — the key ladder and created_at are cheap, and
    losing them means re-merging from scratch.
    """
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    counts = {}
    with db() as c:
        for table, col in (("event", "added_at"),
                           ("recheck_log", "at"),
                           ("listing", "last_seen")):
            try:
                n = c.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} < ?",
                              (cutoff,)).fetchone()[0]
                counts[table] = n
                if n and not dry_run:
                    c.execute(f"DELETE FROM {table} WHERE {col} < ?", (cutoff,))
            except sqlite3.OperationalError:
                counts[table] = 0
    return counts
