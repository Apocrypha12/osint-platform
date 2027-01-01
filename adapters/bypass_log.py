"""Log and analyze bypass attempts to track strategy effectiveness."""
import sqlite3
from datetime import datetime, timedelta, timezone

from db import utcnow_iso


def ensure_schema(conn):
    """Create bypass_attempts table if it doesn't exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bypass_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            strategy TEXT NOT NULL,
            ok INTEGER NOT NULL,
            http_status INTEGER,
            error TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bypass_target ON bypass_attempts(target_id, created_at)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bypass_strategy_state (
            strategy TEXT PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 1,
            reason TEXT,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bypass_health_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy TEXT NOT NULL,
            attempts INTEGER NOT NULL,
            wins INTEGER NOT NULL,
            pct REAL NOT NULL,
            taken_at TEXT NOT NULL
        )
    """)
    conn.commit()


def log_attempts(conn, target_id, username, attempts):
    """Persist every strategy attempt so you can see which endpoints are still alive."""
    ensure_schema(conn)
    for a in attempts:
        conn.execute(
            """INSERT INTO bypass_attempts (target_id, username, strategy, ok, http_status, error, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (target_id, username, a.get("strategy", "?"),
             1 if a.get("ok") else 0, a.get("http"), a.get("error"), utcnow_iso()),
        )
    conn.commit()


def last_success(conn, target_id):
    """Get the most recent successful bypass for a target."""
    ensure_schema(conn)
    row = conn.execute(
        """SELECT strategy, created_at FROM bypass_attempts
           WHERE target_id = ? AND ok = 1
           ORDER BY created_at DESC LIMIT 1""",
        (target_id,),
    ).fetchone()
    return {"strategy": row[0], "at": row[1]} if row else None


def last_attempts(conn, target_id, limit=10):
    """Get the last N bypass attempts for a target."""
    ensure_schema(conn)
    rows = conn.execute(
        """SELECT strategy, ok, http_status, error, created_at
           FROM bypass_attempts WHERE target_id = ?
           ORDER BY created_at DESC LIMIT ?""",
        (target_id, limit),
    ).fetchall()
    return [dict(zip(["strategy", "ok", "http_status", "error", "created_at"], r)) for r in rows]


def strategy_health(conn):
    """Per-strategy success rate across all targets — tells you which endpoint to drop."""
    ensure_schema(conn)
    rows = conn.execute("""
        SELECT strategy,
               COUNT(*) AS attempts,
               SUM(ok) AS wins,
               ROUND(100.0 * SUM(ok) / COUNT(*), 1) AS pct
        FROM bypass_attempts
        GROUP BY strategy
        ORDER BY pct DESC
    """).fetchall()
    return [dict(zip(["strategy", "attempts", "wins", "pct"], r)) for r in rows]


def targets_with_bypass_info(conn):
    """Get all targets with their last successful bypass strategy (if any)."""
    ensure_schema(conn)
    rows = conn.execute("""
        SELECT t.*, b.strategy AS bypass_strategy, b.created_at AS bypass_at
        FROM targets t
        LEFT JOIN (
            SELECT target_id, strategy, created_at,
                   ROW_NUMBER() OVER (PARTITION BY target_id ORDER BY created_at DESC) rn
            FROM bypass_attempts WHERE ok = 1
        ) b ON b.target_id = t.id AND b.rn = 1
    """).fetchall()
    return [dict(r) for r in rows]


def prune_dead_strategies(conn, min_attempts=20, min_pct=0.0):
    """Disable strategies with a real sample and no successes (or at most min_pct)."""
    ensure_schema(conn)
    pruned = []
    for r in strategy_health(conn):
        if r["attempts"] >= min_attempts and r["pct"] <= min_pct:
            conn.execute(
                """INSERT INTO bypass_strategy_state (strategy, enabled, reason, updated_at)
                   VALUES (?, 0, ?, ?)
                   ON CONFLICT(strategy) DO UPDATE SET
                       enabled = 0, reason = excluded.reason, updated_at = excluded.updated_at""",
                (r["strategy"], f"{r['wins']}/{r['attempts']} ({r['pct']}%)", utcnow_iso()),
            )
            pruned.append(r["strategy"])
    conn.commit()
    return pruned


def disabled_strategies(conn):
    ensure_schema(conn)
    rows = conn.execute("SELECT strategy FROM bypass_strategy_state WHERE enabled = 0").fetchall()
    return {r[0] for r in rows}


def reenable_strategy(conn, strategy):
    ensure_schema(conn)
    conn.execute(
        "UPDATE bypass_strategy_state SET enabled = 1, updated_at = ? WHERE strategy = ?",
        (utcnow_iso(), strategy),
    )
    conn.commit()


def health(db):
    """Entry point for the app: py_worker passes the connection as `db`."""
    return strategy_health(db)


def strategy_state(conn):
    ensure_schema(conn)
    rows = conn.execute(
        "SELECT strategy, enabled, reason, updated_at FROM bypass_strategy_state"
    ).fetchall()
    return [dict(zip(["strategy", "enabled", "reason", "updated_at"], r)) for r in rows]


def snapshot_health(conn):
    """Record the current per-strategy success rates so the trend can be charted later."""
    ensure_schema(conn)
    now = utcnow_iso()
    for r in strategy_health(conn):
        conn.execute(
            """INSERT INTO bypass_health_snapshots (strategy, attempts, wins, pct, taken_at)
               VALUES (?, ?, ?, ?, ?)""",
            (r["strategy"], r["attempts"], r["wins"], r["pct"], now),
        )
    conn.commit()


def health_trend(conn, strategy, days=30):
    ensure_schema(conn)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    rows = conn.execute(
        """SELECT taken_at, pct FROM bypass_health_snapshots
           WHERE strategy = ? AND taken_at >= ? ORDER BY taken_at""",
        (strategy, cutoff),
    ).fetchall()
    return [{"at": r[0], "pct": r[1]} for r in rows]


def state(db):
    return strategy_state(db)


def reenable(db, strategy):
    reenable_strategy(db, strategy)
    return {"ok": True}


def health_trends(db, days=30):
    ensure_schema(db)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    rows = db.execute(
        """SELECT strategy, taken_at, pct FROM bypass_health_snapshots
           WHERE taken_at >= ? ORDER BY strategy, taken_at""",
        (cutoff,),
    ).fetchall()
    out = {}
    for strategy, taken_at, pct in rows:
        out.setdefault(strategy, []).append({"at": taken_at, "pct": pct})
    return out


def week_over_week(db, drop_points=20):
    """Strategies whose average success rate fell by drop_points or more since last week."""
    ensure_schema(db)
    now = datetime.now(timezone.utc)
    week_ago = (now - timedelta(days=7)).isoformat()
    two_weeks_ago = (now - timedelta(days=14)).isoformat()
    rows = db.execute(
        """SELECT strategy,
                  AVG(CASE WHEN taken_at >= ? THEN pct END) AS this_week,
                  AVG(CASE WHEN taken_at >= ? AND taken_at < ? THEN pct END) AS last_week
           FROM bypass_health_snapshots GROUP BY strategy""",
        (week_ago, two_weeks_ago, week_ago),
    ).fetchall()
    alerts = []
    for strategy, this_week, last_week in rows:
        if this_week is None or last_week is None:
            continue
        drop = last_week - this_week
        if drop >= drop_points:
            alerts.append({
                "strategy": strategy,
                "this_week": round(this_week, 1),
                "last_week": round(last_week, 1),
                "drop": round(drop, 1),
            })
    return alerts
