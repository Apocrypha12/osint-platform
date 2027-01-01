-- Complete avatar tracking schema

-- Cache columns on targets (already added)
ALTER TABLE targets ADD COLUMN avatar_phash TEXT;
ALTER TABLE targets ADD COLUMN avatar_phash_url TEXT;

-- Avatar history: track every distinct avatar + when it was used
CREATE TABLE IF NOT EXISTS avatar_history (
    id            INTEGER PRIMARY KEY,
    target_id     INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    url           TEXT    NOT NULL,
    phash         TEXT,
    local_path    TEXT,
    first_seen_at TEXT    NOT NULL,
    last_seen_at  TEXT,           -- when avatar was retired
    UNIQUE (target_id, url)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_targets_avatar_phash ON targets(avatar_phash);
CREATE INDEX IF NOT EXISTS idx_avatar_history_phash ON avatar_history(phash);
CREATE INDEX IF NOT EXISTS idx_avatar_history_timeline ON avatar_history(target_id, last_seen_at);
