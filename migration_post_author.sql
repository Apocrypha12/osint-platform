-- Track post author in comments table for outbound engagement analysis

ALTER TABLE comments ADD COLUMN post_author_id TEXT;
ALTER TABLE comments ADD COLUMN post_author_username TEXT;

-- Index for post author queries
CREATE INDEX IF NOT EXISTS idx_comments_post_author ON comments(post_author_id, source);

-- Query: who target commented on
-- SELECT post_author_username, COUNT(*) FROM comments
-- WHERE author_id = ? AND source = 'outbound'
-- GROUP BY post_author_id ORDER BY COUNT(*) DESC;
