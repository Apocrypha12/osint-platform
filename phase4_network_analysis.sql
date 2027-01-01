-- Phase 4: Network analysis queries
-- Find connections between targets (shared followers, interactions)

-- Accounts that follow both targets (strong identity signal)
-- Use to link burners or find real account behind fake persona
WITH target_a_followers AS (
    SELECT user_id, username
    FROM follower_snapshot_members
    WHERE snapshot_id = (
        SELECT id FROM follower_snapshots
        WHERE target_id = ? AND complete = 1
        ORDER BY captured_at DESC LIMIT 1
    )
),
target_b_followers AS (
    SELECT user_id
    FROM follower_snapshot_members
    WHERE snapshot_id = (
        SELECT id FROM follower_snapshots
        WHERE target_id = ? AND complete = 1
        ORDER BY captured_at DESC LIMIT 1
    )
)
SELECT a.user_id, a.username, COUNT(*) AS mutual_follows
FROM target_a_followers a
JOIN target_b_followers b ON b.user_id = a.user_id
GROUP BY a.user_id
ORDER BY mutual_follows DESC;

-- Top accounts interacting with target (comments + reactions)
-- Used to identify active community members, shills, or harassers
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

-- Cross-platform interaction graph
-- Find who comments on target across multiple platforms
SELECT DISTINCT
    c.author_id,
    c.author_username,
    c.platform,
    COUNT(*) AS post_comments,
    GROUP_CONCAT(DISTINCT c.platform, ',') AS platforms
FROM comments c
WHERE c.post_id IN (SELECT post_id FROM posts WHERE target_id = ?)
GROUP BY c.author_id
HAVING COUNT(DISTINCT c.platform) > 1
ORDER BY post_comments DESC;
