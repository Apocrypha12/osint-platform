"""Timeline accessor: unified chronological view of all target events."""
from __future__ import annotations
from pathlib import Path

from db import connect

TIMELINE_SQL = Path(__file__).parent / "timeline.sql"
HISTOGRAM_SQL = Path(__file__).parent / "histogram.sql"

_EPOCH = "1970-01-01T00:00:00"
_FUTURE = "9999-12-31T00:00:00"


def get_timeline(
    db_path: Path,
    target_id: int,
    *,
    since: str | None = None,
    until: str | None = None,
    limit: int = 300,
    comment_mode: str = "all",
) -> list[dict]:
    """Fetch timeline for a target: posts, comments, follows, events, stories.

    Args:
        db_path: path to osint.db
        target_id: target to fetch timeline for
        since: inclusive start date (ISO format, e.g. "2027-01-01T00:00:00")
        until: exclusive end date (ISO format)
        limit: max rows to return
        comment_mode: "all" (all comments on target's posts), "target" (only target's own),
                     or "others" (only others' comments on target's posts)

    Returns:
        Rows ordered by timestamp DESC (newest first).
    """
    if comment_mode not in ("all", "target", "others"):
        raise ValueError(f"bad comment_mode: {comment_mode}")

    sql = TIMELINE_SQL.read_text()
    conn = connect(db_path)
    try:
        # Fetch target's user_id for comment filtering
        target_row = conn.execute(
            "SELECT user_id FROM targets WHERE id = ?", (target_id,)
        ).fetchone()
        target_uid = target_row["user_id"] if target_row else ""

        rows = conn.execute(
            sql,
            {
                "tid": target_id,
                "since": since or _EPOCH,
                "until": until or _FUTURE,
                "limit": limit,
                "comment_mode": comment_mode,
                "target_uid": target_uid,
            },
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_histogram(
    db_path: Path,
    target_id: int,
    *,
    since: str | None = None,
    until: str | None = None,
    comment_mode: str = "all",
) -> list[dict]:
    """Fetch activity histogram by day and event kind.

    Args:
        db_path: path to osint.db
        target_id: target to fetch histogram for
        since: inclusive start date (ISO format)
        until: exclusive end date (ISO format)
        comment_mode: "all", "target", or "others" for comment filtering

    Returns:
        Rows with (day, kind, n) grouped by day and event kind.
    """
    if comment_mode not in ("all", "target", "others"):
        raise ValueError(f"bad comment_mode: {comment_mode}")

    sql = HISTOGRAM_SQL.read_text()
    conn = connect(db_path)
    try:
        # Fetch target's user_id for comment filtering
        target_row = conn.execute(
            "SELECT user_id FROM targets WHERE id = ?", (target_id,)
        ).fetchone()
        target_uid = target_row["user_id"] if target_row else ""

        rows = conn.execute(
            sql,
            {
                "tid": target_id,
                "since": since or _EPOCH,
                "until": until or _FUTURE,
                "comment_mode": comment_mode,
                "target_uid": target_uid,
            },
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
