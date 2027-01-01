-- Timeline: unified chronological view of all events for a target
-- Date filters push down into each branch to use indexes
WITH target_posts AS (
    SELECT platform, post_id FROM posts WHERE target_id = :tid
)
SELECT 'post' AS kind,
       COALESCE(taken_at, first_seen_at) AS ts,
       post_id AS ref,
       url AS link,
       caption AS text,
       NULL AS actor
FROM posts
WHERE target_id = :tid
  AND COALESCE(taken_at, first_seen_at) >= :since
  AND COALESCE(taken_at, first_seen_at) <  :until

UNION ALL

SELECT 'comment',
       COALESCE(c.created_at, c.captured_at),
       c.comment_id,
       NULL,
       c.text,
       c.author_username
FROM comments c
JOIN target_posts tp ON tp.platform = c.platform AND tp.post_id = c.post_id
WHERE COALESCE(c.created_at, c.captured_at) >= :since
  AND COALESCE(c.created_at, c.captured_at) <  :until
  AND (
        :comment_mode = 'all'
     OR (:comment_mode = 'target' AND c.author_id = :target_uid)
     OR (:comment_mode = 'others' AND c.author_id != :target_uid)
  )

UNION ALL

SELECT fe.event,
       fe.detected_at,
       fe.user_id,
       NULL,
       NULL,
       fe.username
FROM follow_events fe
WHERE fe.target_id = :tid
  AND fe.detected_at >= :since
  AND fe.detected_at <  :until

UNION ALL

SELECT pe.event,
       pe.detected_at,
       pe.post_id,
       pe.url,
       pe.caption,
       NULL
FROM post_events pe
WHERE pe.target_id = :tid
  AND pe.detected_at >= :since
  AND pe.detected_at <  :until

UNION ALL

SELECT 'story',
       captured_at,
       story_id,
       NULL,
       NULL,
       NULL
FROM stories
WHERE target_id = :tid
  AND captured_at >= :since
  AND captured_at <  :until

ORDER BY ts DESC
LIMIT :limit;
