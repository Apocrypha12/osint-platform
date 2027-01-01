-- Add source column to comments table for tracking inbound vs outbound comments

ALTER TABLE comments ADD COLUMN source TEXT NOT NULL DEFAULT 'inbound';

-- Index for source filtering
CREATE INDEX IF NOT EXISTS idx_comments_source ON comments(platform, source);

-- Query examples:
-- Inbound (on target's posts):
-- SELECT COUNT(*) FROM comments WHERE source = 'inbound' AND platform = ?;

-- Outbound (target comments on others):
-- SELECT COUNT(*) FROM comments WHERE source = 'outbound' AND author_id = ?;

-- Two-way engagement:
-- SELECT author_id, author_username,
--        COUNT(*) AS inbound_comments
-- FROM comments
-- WHERE source = 'inbound' AND platform = ?
-- GROUP BY author_id
-- UNION ALL
-- SELECT author_id, author_username,
--        COUNT(*) AS outbound_comments
-- FROM comments
-- WHERE source = 'outbound'
-- GROUP BY author_id;
