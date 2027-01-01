"""Links between identifiers, with the source of each, and what changed since the last check."""
from datetime import datetime, timezone


def record(db, seed: str, provider: str, links: list, ok: bool = True) -> dict:
    run = db.execute(
        "INSERT INTO evidence_runs (seed, provider, ran_at, ok) VALUES (?, ?, ?, ?)",
        [seed, provider, datetime.now(timezone.utc).isoformat(), 1 if ok else 0],
    ).lastrowid
    if not ok:
        db.commit()
        return {"provider": provider, "errored": True, "first_check": False, "added": [], "not_seen": []}
    for link in links:
        db.execute(
            """INSERT INTO evidence_links (seed, a, relation, b, status, provider, source, first_run, last_run)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (seed, a, relation, b, provider) DO UPDATE SET
                   status = excluded.status, source = excluded.source, last_run = excluded.last_run""",
            [seed, link["a"], link["relation"], link["b"], link["status"], provider,
             link.get("source"), run, run],
        )
    db.commit()
    return _diff(db, seed, provider, run)


def _diff(db, seed, provider, run) -> dict:
    first_check = db.execute(
        "SELECT COUNT(*) FROM evidence_runs WHERE seed = ? AND provider = ? AND ok = 1 AND id < ?",
        [seed, provider, run],
    ).fetchone()[0] == 0
    added = db.execute(
        "SELECT a, relation, b, status, source FROM evidence_links WHERE seed = ? AND provider = ? AND first_run = ?",
        [seed, provider, run],
    ).fetchall()
    not_seen = db.execute(
        "SELECT a, relation, b, status, source FROM evidence_links WHERE seed = ? AND provider = ? AND last_run < ?",
        [seed, provider, run],
    ).fetchall()
    return {
        "provider": provider,
        "errored": False,
        "first_check": first_check,
        "added": [dict(r) for r in added],
        "not_seen": [dict(r) for r in not_seen],
    }


def graph(db, seed: str) -> list:
    rows = db.execute(
        """SELECT a, relation, b, status, provider, source, first_run, last_run
           FROM evidence_links WHERE seed = ? ORDER BY status, provider, b""",
        [seed],
    ).fetchall()
    return [dict(r) for r in rows]
