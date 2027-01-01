-- Avatar pHash caching optimization
-- Cache hash + source URL — auto-invalidate when avatar changes

ALTER TABLE targets ADD COLUMN avatar_phash TEXT;
ALTER TABLE targets ADD COLUMN avatar_phash_url TEXT;

-- Index for cache hits
CREATE INDEX IF NOT EXISTS idx_targets_avatar_phash ON targets(avatar_phash);

-- How it works:
-- 1. First run: downloads all avatars, computes pHash, caches in both columns
-- 2. Subsequent runs: if avatar_phash_url == avatar_url, use cached hash (free)
-- 3. Avatar changes: avatar_url differs from cached avatar_phash_url → recompute
-- 4. Result: O(1) lookup for unchanged avatars, automatic invalidation on change
