"""Broker catalog import and listing state. No network here."""
import csv
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS broker(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, domain TEXT,
  search_url TEXT, optout_url TEXT, source TEXT,
  UNIQUE(name, domain));
CREATE TABLE IF NOT EXISTS listing(
  id INTEGER PRIMARY KEY,
  broker_id INTEGER NOT NULL REFERENCES broker(id) ON DELETE CASCADE,
  identity_id INTEGER,
  status TEXT NOT NULL DEFAULT 'unknown',
  score INTEGER NOT NULL DEFAULT 0,
  evidence TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  UNIQUE(broker_id, identity_id));
CREATE TABLE IF NOT EXISTS recheck_log(
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, broker_id INTEGER,
  status TEXT, score INTEGER, note TEXT);
CREATE INDEX IF NOT EXISTS idx_listing_status ON listing(status);
"""

# Catalog column aliases. The public datasets disagree on every field name.
ALIAS = {
    "name": ("name", "company", "broker", "company_name", "site"),
    "domain": ("domain", "website", "url", "homepage"),
    "search_url": ("search_url", "page_url", "search_fillable_url"),
    "optout_url": ("optout_url", "optOutUrl", "opt_out_url", "removal_url"),
    "fillable": ("search_fillable", "fillable", "automatable"),
}

STATUSES = ("listed", "possible", "cleared", "blocked", "error", "unknown",
            "manual")


def _path():
    return os.environ.get("PII_DB", "pii.sqlite3")


@contextmanager
def db():
    c = sqlite3.connect(_path())
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def init():
    with db() as c:
        c.executescript(SCHEMA)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _pick(row, key):
    for a in ALIAS[key]:
        if row.get(a):
            return str(row[a]).strip()
    return ""


def _truthy(v):
    return str(v).strip().lower() in ("1", "true", "yes", "y", "t")


def import_catalog(path, source="catalog", only_fillable=False, limit=None):
    """Accepts any of the public opt-out CSVs. Returns (added, skipped)."""
    added = skipped = 0
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh):
            name = _pick(row, "name")
            if not name:
                skipped += 1
                continue
            search = _pick(row, "search_url")
            if only_fillable and not (_truthy(_pick(row, "fillable")) and search):
                skipped += 1
                continue
            domain = _pick(row, "domain")
            with db() as c:
                cur = c.execute(
                    "INSERT OR IGNORE INTO broker(name,domain,search_url,"
                    "optout_url,source) VALUES(?,?,?,?,?)",
                    (name, domain, search or None, _pick(row, "optout_url"),
                     source))
                added += 1 if cur.rowcount else 0
                skipped += 0 if cur.rowcount else 1
            if limit and added >= limit:
                break
    return added, skipped


def all_brokers(searchable_only=False):
    with db() as c:
        q = "SELECT * FROM broker"
        if searchable_only:
            q += " WHERE search_url IS NOT NULL AND search_url != ''"
        return [dict(r) for r in c.execute(q + " ORDER BY name")]


def mark(broker_id, identity_id, status="manual", score=0, evidence=""):
    stamp = now()
    with db() as c:
        c.execute(
            "INSERT INTO listing(broker_id,identity_id,status,score,evidence,"
            "first_seen,last_seen) VALUES(?,?,?,?,?,?,?)"
            " ON CONFLICT(broker_id,identity_id) DO UPDATE SET"
            " status=excluded.status, score=excluded.score,"
            " evidence=excluded.evidence, last_seen=excluded.last_seen",
            (broker_id, identity_id, status, score, evidence, stamp, stamp))


def listings(identity_id, status=None):
    with db() as c:
        q = ("SELECT l.*, b.name, b.domain, b.optout_url FROM listing l"
             " JOIN broker b ON b.id = l.broker_id WHERE l.identity_id=?")
        args = [identity_id]
        if status:
            q += " AND l.status=?"
            args.append(status)
        return [dict(r) for r in c.execute(q + " ORDER BY b.name", args)]


def log(broker_id, status, score, note=""):
    with db() as c:
        c.execute("INSERT INTO recheck_log(at,broker_id,status,score,note)"
                  " VALUES(?,?,?,?,?)", (now(), broker_id, status, score, note))


def summary(identity_id):
    rows = listings(identity_id)
    out = {}
    for r in rows:
        out[r["status"]] = out.get(r["status"], 0) + 1
    return out


def stamp_norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip().lower()
