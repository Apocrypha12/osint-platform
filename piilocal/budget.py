"""Per-source daily call ledger. Stops you burning a free tier by accident."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

CAPS = {"hibp": 100, "cavalier": 3, "proxynova": 40, "courts": 500,
        "nhtsa": 100, "census": 500, "stripe": 200, "rdap": 100,
        "doh": 400, "vpic": 200}

SCHEMA = """
CREATE TABLE IF NOT EXISTS source_use(
  source TEXT NOT NULL, day TEXT NOT NULL, calls INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(source, day));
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


def _day():
    return datetime.now(timezone.utc).date().isoformat()


def remaining(source):
    """Remaining calls for source today."""
    with db() as c:
        row = c.execute("SELECT calls FROM source_use WHERE source=? AND day=?",
                        (source, _day())).fetchone()
    return CAPS.get(source, 100) - (row["calls"] if row else 0)


def spend(source):
    """Returns True if the call may proceed. Never raises."""
    if remaining(source) <= 0:
        return False
    with db() as c:
        c.execute("INSERT INTO source_use(source,day,calls) VALUES(?,?,1)"
                  " ON CONFLICT(source,day) DO UPDATE SET calls=calls+1",
                  (source, _day()))
    return True


def report():
    """Daily usage report."""
    today = _day()
    with db() as c:
        rows = {r["source"]: r["calls"] for r in c.execute(
            "SELECT source, calls FROM source_use WHERE day=?", (today,))}
    out = []
    for src, cap in sorted(CAPS.items()):
        used = rows.get(src, 0)
        out.append({"source": src, "used": used, "cap": cap,
                    "left": cap - used,
                    "state": "exhausted" if used >= cap
                    else ("low" if used > cap * 0.8 else "ok")})
    return out
