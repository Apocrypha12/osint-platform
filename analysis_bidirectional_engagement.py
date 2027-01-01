"""Bidirectional engagement analysis with outbound comments."""
from __future__ import annotations

from db import connect


def engagement_both_directions(db_path, target_id: int) -> dict:
    """Analyze target's engagement in both directions.

    Returns:
        {
            "inbound_unique_commenters": int,  # who comments on target
            "outbound_accounts_engaged": int,  # how many different accounts target comments on
            "bidirectional": int,               # accounts with both inbound and outbound
            "inbound_only": int,
            "outbound_only": int,
        }
    """
    conn = connect(db_path)
    try:
        target = conn.execute(
            "SELECT platform, user_id FROM targets WHERE id=?", (target_id,)
        ).fetchone()

        # Comments on target's posts (inbound)
        inbound = conn.execute(
            """SELECT COUNT(DISTINCT author_id) FROM comments
               WHERE post_id IN (
                   SELECT id FROM posts WHERE target_id = ?
               ) AND source = 'inbound'""",
            (target_id,),
        ).fetchone()[0]

        # Comments target made on others (outbound)
        outbound = conn.execute(
            """SELECT COUNT(DISTINCT post_id) FROM comments
               WHERE author_id = ? AND source = 'outbound'""",
            (target["user_id"],),
        ).fetchone()[0]

        # Two-way engagement (accounts that both comment on target and receive comments)
        bidirectional = conn.execute(
            """
            WITH inbound_accounts AS (
                SELECT DISTINCT author_id FROM comments
                WHERE post_id IN (SELECT id FROM posts WHERE target_id = ?)
                  AND source = 'inbound'
            ),
            outbound_posts AS (
                SELECT DISTINCT author_id FROM posts
                WHERE author_id IN (
                    SELECT DISTINCT post_id FROM comments
                    WHERE author_id = ? AND source = 'outbound'
                )
            )
            SELECT COUNT(*) FROM inbound_accounts
            WHERE author_id IN (SELECT author_id FROM outbound_posts)
            """,
            (target_id, target["user_id"]),
        ).fetchone()[0]

        return {
            "inbound_unique_commenters": inbound,
            "outbound_accounts_engaged": outbound,
            "bidirectional": bidirectional,
            "inbound_only": inbound - bidirectional,
            "outbound_only": outbound - bidirectional,
        }

    finally:
        conn.close()


def mutual_engagers(db_path, target_id: int, limit: int = 50) -> list[dict]:
    """Accounts that both comment on target and receive comments from target.

    Strong signal for close relationships, coordinated activity, or alt accounts.
    """
    conn = connect(db_path)
    try:
        target = conn.execute(
            "SELECT user_id FROM targets WHERE id=?", (target_id,)
        ).fetchone()

        rows = conn.execute(
            """
            WITH inbound_commenters AS (
                SELECT DISTINCT author_id, author_username FROM comments
                WHERE post_id IN (SELECT id FROM posts WHERE target_id = ?)
                  AND source = 'inbound'
            ),
            outbound_targets AS (
                SELECT DISTINCT author_id, author_username FROM comments
                WHERE author_id = ? AND source = 'outbound'
            )
            SELECT
                ic.author_id,
                ic.author_username,
                (SELECT COUNT(*) FROM comments
                 WHERE author_id = ic.author_id AND source = 'inbound'
                   AND post_id IN (SELECT id FROM posts WHERE target_id = ?)) AS inbound_count,
                (SELECT COUNT(*) FROM comments
                 WHERE author_id = ? AND post_id IN (
                     SELECT id FROM posts WHERE author_id = ic.author_id)
                   AND source = 'outbound') AS outbound_count
            FROM inbound_commenters ic
            WHERE ic.author_id IN (SELECT author_id FROM outbound_targets)
            ORDER BY (inbound_count + outbound_count) DESC
            LIMIT ?
            """,
            (target_id, target["user_id"], target_id, target["user_id"], limit),
        ).fetchall()

        return [dict(r) for r in rows]

    finally:
        conn.close()
