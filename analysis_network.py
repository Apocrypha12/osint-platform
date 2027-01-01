"""Network analysis: shared followers, interactions, cross-platform linkage."""
from __future__ import annotations

from db import connect

SHARED_FOLLOWERS_SQL = """
WITH a AS (
    SELECT user_id, username FROM follower_snapshot_members
    WHERE snapshot_id = (
        SELECT id FROM follower_snapshots
        WHERE target_id = ? AND complete = 1
        ORDER BY captured_at DESC LIMIT 1
    )
),
b AS (
    SELECT user_id FROM follower_snapshot_members
    WHERE snapshot_id = (
        SELECT id FROM follower_snapshots
        WHERE target_id = ? AND complete = 1
        ORDER BY captured_at DESC LIMIT 1
    )
)
SELECT a.user_id, a.username
FROM a
JOIN b ON b.user_id = a.user_id
ORDER BY a.username;
"""

TOP_INTERACTORS_SQL = """
SELECT
    author_id,
    author_username,
    COUNT(*) AS interactions,
    SUM(CASE WHEN like_count > 0 THEN 1 ELSE 0 END) AS engagement_count
FROM comments
WHERE post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
GROUP BY author_id
ORDER BY interactions DESC
LIMIT 20;
"""

CROSS_PLATFORM_INTERACTORS_SQL = """
SELECT DISTINCT
    c.author_id,
    c.author_username,
    COUNT(*) AS post_comments,
    GROUP_CONCAT(DISTINCT c.platform, ',') AS platforms
FROM comments c
WHERE c.post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
GROUP BY c.author_id
HAVING COUNT(DISTINCT c.platform) > 1
ORDER BY post_comments DESC;
"""


def shared_followers(db_path, target_a: int, target_b: int) -> list[dict]:
    """Find accounts that follow both targets.

    Strong identity signal — use to link burners or find real account.

    Args:
        db_path: path to osint.db
        target_a: first target ID
        target_b: second target ID

    Returns:
        List of {"user_id", "username"} dicts
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(SHARED_FOLLOWERS_SQL, (target_a, target_b)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def top_interactors(db_path, target_id: int) -> list[dict]:
    """Find accounts that comment most on target's posts.

    Used to identify:
    - Active community members
    - Shills / spam bots
    - Harassers or trolls

    Args:
        db_path: path to osint.db
        target_id: target ID

    Returns:
        List of {"author_id", "author_username", "interactions", "engagement_count"}
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(TOP_INTERACTORS_SQL, (target_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def cross_platform_interactors(db_path, target_id: int) -> list[dict]:
    """Find accounts that interact with target on multiple platforms.

    Strong signal — organized campaigns usually span platforms.

    Args:
        db_path: path to osint.db
        target_id: target ID

    Returns:
        List of {"author_id", "author_username", "post_comments", "platforms"}
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(CROSS_PLATFORM_INTERACTORS_SQL, (target_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_targets(db_path) -> list[dict]:
    """List all tracked targets for dropdown menus."""
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT id, platform, username, user_id FROM targets "
            "ORDER BY platform, username"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
