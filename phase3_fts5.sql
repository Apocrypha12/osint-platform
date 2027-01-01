-- Phase 3: Full-text search on captions, comments, bios
-- FTS5 virtual table for millisecond-speed text search

CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
    kind,       -- "post", "comment", "bio"
    ref,        -- post_id, comment_id, or target_id
    text,       -- caption, comment text, or bio
    content=''  -- external content storage (we store text in FTS table)
);

-- Index for common searches
CREATE INDEX IF NOT EXISTS idx_search_fts_kind ON search_fts(kind);

-- Usage (Python):
--
-- # On post insert:
-- conn.execute("INSERT INTO search_fts (kind, ref, text) VALUES (?, ?, ?)",
--              ("post", p.post_id, p.caption or ""))
--
-- # On comment insert:
-- conn.execute("INSERT INTO search_fts (kind, ref, text) VALUES (?, ?, ?)",
--              ("comment", c.comment_id, c.text or ""))
--
-- # On profile update:
-- conn.execute("INSERT INTO search_fts (kind, ref, text) VALUES (?, ?, ?)",
--              ("bio", target_id, profile.bio or ""))
--
-- # Query:
-- SELECT kind, ref,
--        snippet(search_fts, 2, '[', ']', '…', 12) AS hit,
--        rank
-- FROM search_fts
-- WHERE search_fts MATCH ?
-- ORDER BY rank
-- LIMIT 50;
