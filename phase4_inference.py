"""Phase 4: Inference functions for investigation."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from db import connect


def infer_timezone(db_path: Path, target_id: int) -> int | None:
    """Rough UTC offset from the quietest 3-hour window in posting times.

    Lowest-activity window is almost always the sleep window.
    Assume sleep starts ~01:00 local time, infer backward to UTC.

    Returns: UTC offset in hours (e.g., -5 for EST, +9 for JST)
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT CAST(strftime('%H', taken_at) AS INTEGER) AS hour, "
            "       COUNT(*) AS n "
            "FROM posts WHERE target_id=? AND taken_at IS NOT NULL "
            "GROUP BY hour",
            (target_id,),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return None

    counts = {r["hour"]: r["n"] for r in rows}

    # Find 3-hour window with lowest total activity
    best_count, sleep_start = min(
        (sum(counts.get((start + i) % 24, 0) for i in range(3)), start)
        for start in range(24)
    )

    # Assume sleep starts around 01:00 local time
    # If quiet window is 22:00-01:00 UTC, local start is 01:00, so UTC+3
    offset = (1 - sleep_start) % 24
    return offset - 24 if offset > 12 else offset


def username_variants(username: str) -> list[str]:
    """Generate plausible username variants across platforms.

    Takes one username and generates common variations:
    - Underscore/dot variations
    - Prefix/suffix variations (real, the, official)
    - Numeric variations

    Feed results to identity resolver (Aliens_eye, etc).
    """
    base = username.lower().strip("._")
    variants = {
        base.replace("_", ""),       # remove underscores
        base.replace(".", ""),       # remove dots
        base.replace("_", "."),      # swap underscores for dots
        base.replace(".", "_"),      # swap dots for underscores
        base + "_",                  # trailing underscore
        base + "1",                  # trailing number
        base + ".official",          # official suffix
        "real" + base,               # real prefix
        "the" + base,                # the prefix
        base + "_official",          # official variant
    }
    variants.discard(base)  # don't return original
    return sorted(variants)


def detect_refollows(db_path: Path, target_id: int) -> list[dict]:
    """Detect follow → unfollow → follow sequences.

    A refollow is a signal:
    - Real account: someone unfollowed and came back
    - Bot: testing follow/unfollow behavior
    - Burner: account that was inactive/gone, came back

    Returns: list of {"user_id", "username", "refollowed_at"}
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT user_id, username, event, detected_at "
            "FROM follow_events WHERE target_id=? "
            "ORDER BY user_id, detected_at",
            (target_id,),
        ).fetchall()
    finally:
        conn.close()

    refollows = []
    prev_event = {}
    for r in rows:
        uid = r["user_id"]
        if prev_event.get(uid) == "unfollow" and r["event"] == "follow":
            refollows.append({
                "user_id": uid,
                "username": r["username"],
                "refollowed_at": r["detected_at"],
            })
        prev_event[uid] = r["event"]
    return refollows


def days_since_last_post(db_path: Path, target_id: int) -> int | None:
    """Days since target's last post.

    Going silent is a signal:
    - Account taken over
    - Account abandoned
    - Spam/bot cleanup

    Cross-reference with follow_events to see if followers dropped too.
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT MAX(taken_at) AS last FROM posts WHERE target_id=?",
            (target_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row or not row["last"]:
        return None

    last = datetime.fromisoformat(row["last"])
    now = datetime.now(timezone.utc)
    return (now - last).days


def check_follow_drop_coincidence(db_path: Path, target_id: int,
                                  days_threshold: int = 30) -> dict | None:
    """Check if posting silence coincides with follower drop.

    Returns: {
        "days_since_last_post": int,
        "followers_then": int,
        "followers_now": int,
        "drop_percent": float,
        "timeline": list of events around silence start
    }
    """
    conn = connect(db_path)
    try:
        # Last post
        last_post = conn.execute(
            "SELECT MAX(taken_at) AS last FROM posts WHERE target_id=?",
            (target_id,),
        ).fetchone()
        if not last_post or not last_post["last"]:
            return None

        last_post_dt = datetime.fromisoformat(last_post["last"])
        days = (datetime.now(timezone.utc) - last_post_dt).days

        if days < days_threshold:
            return None  # Not silent long enough to matter

        # Follower count before silence
        followers_before = conn.execute(
            "SELECT follower_count FROM profile_snapshots "
            "WHERE target_id=? AND captured_at < ? "
            "ORDER BY captured_at DESC LIMIT 1",
            (target_id, last_post_dt.isoformat()),
        ).fetchone()

        # Follower count after silence started
        followers_after = conn.execute(
            "SELECT follower_count FROM profile_snapshots "
            "WHERE target_id=? AND captured_at >= ? "
            "ORDER BY captured_at DESC LIMIT 1",
            (target_id, last_post_dt.isoformat()),
        ).fetchone()

        if not followers_before or not followers_after:
            return None

        before = followers_before["follower_count"] or 0
        after = followers_after["follower_count"] or 0
        drop_pct = ((before - after) / before * 100) if before > 0 else 0

        return {
            "days_since_last_post": days,
            "followers_then": before,
            "followers_now": after,
            "followers_lost": before - after,
            "drop_percent": round(drop_pct, 1),
            "signal": "high" if drop_pct > 20 else "medium" if drop_pct > 5 else "low",
        }
    finally:
        conn.close()
