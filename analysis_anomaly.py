"""Follower velocity — detect anomalies in growth/drop patterns."""
from __future__ import annotations

from db import connect


def follower_velocity(db_path, target_id: int) -> list[dict]:
    """Calculate follower count deltas between consecutive snapshots.

    Returns: [{
        "at": "2026-12-15T10:00:00",
        "delta": +50,           # followers gained/lost
        "total": 5000,          # current follower count
        "pct_change": 1.0,      # percent change
        "anomaly": False,       # true if >10% change
    }, ...]

    Use for: Detecting bought followers (spike), purges (drop), takeovers.
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            """SELECT captured_at, follower_count FROM profile_snapshots
               WHERE target_id=? AND follower_count IS NOT NULL
               ORDER BY captured_at""",
            (target_id,),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return []

    out = []
    for i in range(1, len(rows)):
        prev_count = rows[i - 1]["follower_count"]
        cur_count = rows[i]["follower_count"]
        delta = cur_count - prev_count

        pct_change = (delta / prev_count * 100) if prev_count > 0 else 0
        is_anomaly = abs(pct_change) > 10  # >10% change is worth flagging

        out.append({
            "at": rows[i]["captured_at"],
            "delta": delta,
            "total": cur_count,
            "pct_change": pct_change,
            "anomaly": is_anomaly,
        })

    return out


def detect_follower_anomalies(db_path, target_id: int, threshold_pct: float = 10.0) -> list[dict]:
    """Find significant follower count changes.

    Args:
        threshold_pct: Percent change to flag (default 10%)

    Returns: Only anomalous snapshots.
    """
    velocity = follower_velocity(db_path, target_id)
    return [v for v in velocity if abs(v["pct_change"]) >= threshold_pct]
