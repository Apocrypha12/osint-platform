-- Histogram: activity by day and event kind
WITH target_posts AS (
    SELECT platform, post_id FROM posts WHERE target_id = :tid
),
events AS (
    SELECT COALESCE(taken_at, first_seen_at) AS ts, 'post' AS kind
    FROM posts
    WHERE target_id = :tid

    UNION ALL

    SELECT COALESCE(c.created_at, c.captured_at), 'comment'
    FROM comments c
    JOIN target_posts tp ON tp.platform = c.platform AND tp.post_id = c.post_id
    WHERE (
          :comment_mode = 'all'
       OR (:comment_mode = 'target' AND c.author_id = :target_uid)
       OR (:comment_mode = 'others' AND c.author_id != :target_uid)
    )

    UNION ALL

    SELECT fe.detected_at, fe.event
    FROM follow_events fe
    WHERE fe.target_id = :tid

    UNION ALL

    SELECT pe.detected_at, pe.event
    FROM post_events pe
    WHERE pe.target_id = :tid

    UNION ALL

    SELECT captured_at, 'story'
    FROM stories
    WHERE target_id = :tid
)
SELECT substr(ts, 1, 10) AS day, kind, COUNT(*) AS n
FROM events
WHERE ts >= :since AND ts < :until
GROUP BY day, kind
ORDER BY day;
