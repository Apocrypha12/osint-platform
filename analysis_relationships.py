"""Relationship analysis from comment graph: who engages with whom."""
from __future__ import annotations

from db import connect

# Accounts that repeatedly comment on the same posts — likely connected
CO_COMMENTERS_SQL = """
SELECT c1.author_id AS a_id, c1.author_username AS a_name,
       c2.author_id AS b_id, c2.author_username AS b_name,
       COUNT(DISTINCT c1.post_id) AS shared_posts
FROM comments c1
JOIN comments c2
  ON c1.post_id = c2.post_id
 AND c1.author_id < c2.author_id
WHERE c1.post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
GROUP BY c1.author_id, c2.author_id
HAVING shared_posts >= 2
ORDER BY shared_posts DESC
LIMIT 50;
"""

# Accounts that comment on both targets
COMMENTER_OVERLAP_SQL = """
WITH a AS (
    SELECT DISTINCT author_id, author_username FROM comments
    WHERE post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
),
b AS (
    SELECT DISTINCT author_id FROM comments
    WHERE post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
)
SELECT a.author_id, a.author_username
FROM a JOIN b ON b.author_id = a.author_id
ORDER BY a.author_username;
"""

# Per-commenter engagement profile
ENGAGEMENT_SQL = """
SELECT author_id, author_username,
       COUNT(*) AS comments,
       COUNT(DISTINCT post_id) AS posts_commented,
       MIN(created_at) AS first_seen,
       MAX(created_at) AS last_seen
FROM comments
WHERE post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
GROUP BY author_id
ORDER BY comments DESC
LIMIT 50;
"""

# Accounts that both follow and comment (engaged) vs comment-only (drive-by)
FOLLOWER_COMMENTER_SQL = """
SELECT c.author_id, c.author_username, COUNT(*) AS comments
FROM comments c
WHERE c.post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
  AND c.author_id IN (
      SELECT m.user_id FROM follower_snapshot_members m
      WHERE m.snapshot_id = (
          SELECT id FROM follower_snapshots
          WHERE target_id = ? AND complete = 1
          ORDER BY captured_at DESC LIMIT 1)
  )
GROUP BY c.author_id
ORDER BY comments DESC
LIMIT 50;
"""

# Posts target commented on (outbound engagement)
OUTBOUND_SQL = """
SELECT post_id,
       post_author_username,
       COUNT(*) AS comments,
       MIN(created_at) AS first_seen,
       MAX(created_at) AS last_seen
FROM comments
WHERE author_id = ? AND source = 'outbound'
GROUP BY post_id, post_author_username
ORDER BY comments DESC
LIMIT 50;
"""


def co_commenters(db_path, target_id: int) -> list[dict]:
    """Accounts that repeatedly comment on same posts (likely connected).

    Strong signal for friend groups, audience overlap, or same person on multiple accounts.
    """
    conn = connect(db_path)
    try:
        return [dict(r) for r in conn.execute(CO_COMMENTERS_SQL, (target_id,))]
    finally:
        conn.close()


def commenter_overlap(db_path, target_a: int, target_b: int) -> list[dict]:
    """Accounts that comment on both targets.

    Same idea as shared followers, but for engagement instead of following.
    """
    conn = connect(db_path)
    try:
        return [dict(r) for r in conn.execute(
            COMMENTER_OVERLAP_SQL, (target_a, target_b))]
    finally:
        conn.close()


def engagement_profile(db_path, target_id: int) -> list[dict]:
    """Per-commenter engagement stats: frequency, consistency, lifespan.

    Returns: list of {"author_id", "author_username", "comments", "posts_commented", "first_seen", "last_seen"}
    """
    conn = connect(db_path)
    try:
        return [dict(r) for r in conn.execute(ENGAGEMENT_SQL, (target_id,))]
    finally:
        conn.close()


def follower_commenters(db_path, target_id: int) -> list[dict]:
    """Accounts that both follow and comment (engaged) vs comment-only (drive-by).

    Separates real audience (followers who engage) from transient commenters.
    """
    conn = connect(db_path)
    try:
        return [dict(r) for r in conn.execute(
            FOLLOWER_COMMENTER_SQL, (target_id, target_id))]
    finally:
        conn.close()


def outbound_comments(db_path, target_id: int) -> list[dict]:
    """Posts target commented on (outbound engagement).

    Returns list of {"post_id", "post_author_username", "comments", "first_seen", "last_seen"}.
    Groups by post_id — the useful unit is which posts target engaged with.
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT user_id FROM targets WHERE id = ?", (target_id,)
        ).fetchone()
        if not row:
            return []
        return [dict(r) for r in conn.execute(OUTBOUND_SQL, (row["user_id"],))]
    finally:
        conn.close()


# Rollup by post_author_id — who target comments on most
WHO_THEY_COMMENT_ON_SQL = """
SELECT post_author_id,
       post_author_username,
       COUNT(*) AS comments,
       COUNT(DISTINCT post_id) AS posts,
       MIN(created_at) AS first_seen,
       MAX(created_at) AS last_seen
FROM comments
WHERE author_id = ?
  AND source = 'outbound'
  AND post_author_id IS NOT NULL
GROUP BY post_author_id
ORDER BY comments DESC
LIMIT 50;
"""


def who_they_comment_on(db_path, target_id: int) -> list[dict]:
    """Accounts target comments on most (outbound engagement rollup).

    Returns list of {"post_author_id", "post_author_username", "comments", "posts", "first_seen", "last_seen"}.
    Groups by account, not post — shows engagement pattern with specific accounts.

    Mirror of top_interactors() — that shows who comments on target,
    this shows who target comments on.
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT user_id FROM targets WHERE id = ?", (target_id,)
        ).fetchone()
        if not row:
            return []
        return [dict(r) for r in conn.execute(
            WHO_THEY_COMMENT_ON_SQL, (row["user_id"],))]
    finally:
        conn.close()


# Mutual engagement = intersection of inbound and outbound
MUTUAL_ENGAGEMENT_SQL = """
WITH inbound AS (
    SELECT author_id, author_username, COUNT(*) AS on_target
    FROM comments
    WHERE post_id IN (SELECT id FROM posts WHERE target_id = ?)
      AND source = 'inbound'
    GROUP BY author_id
),
outbound AS (
    SELECT post_author_id AS author_id,
           post_author_username AS author_username,
           COUNT(*) AS by_target
    FROM comments
    WHERE author_id = ?
      AND source = 'outbound'
      AND post_author_id IS NOT NULL
    GROUP BY post_author_id
)
SELECT i.author_id,
       i.author_username,
       i.on_target,
       o.by_target
FROM inbound i
JOIN outbound o ON o.author_id = i.author_id
ORDER BY (i.on_target + o.by_target) DESC
LIMIT 50;
"""


def mutual_engagement(db_path, target_id: int) -> list[dict]:
    """Accounts with both inbound and outbound engagement (strongest signal).

    Returns list of {"author_id", "author_username", "on_target", "by_target"}.
    Accounts that both comment on target AND receive comments from target.

    Strongest relationship signal — two-way engagement means a real connection,
    not a fan or a drive-by. Ranked by total engagement (on_target + by_target).
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT user_id FROM targets WHERE id = ?", (target_id,)
        ).fetchone()
        if not row:
            return []
        return [dict(r) for r in conn.execute(
            MUTUAL_ENGAGEMENT_SQL, (target_id, row["user_id"]))]
    finally:
        conn.close()
