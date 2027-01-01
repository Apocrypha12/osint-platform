-- Phase 3: Profile change detection
-- Detect when targets change bio, avatar, or display name

-- Add display_name to snapshots (was missing)
ALTER TABLE profile_snapshots ADD COLUMN display_name TEXT;

-- Event table: track all profile field changes
CREATE TABLE IF NOT EXISTS profile_events (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    field       TEXT    NOT NULL,
    old_value   TEXT,
    new_value   TEXT,
    detected_at TEXT    NOT NULL,
    UNIQUE (target_id, field, detected_at)
);

CREATE INDEX IF NOT EXISTS idx_profile_events_target
    ON profile_events(target_id, detected_at DESC);
