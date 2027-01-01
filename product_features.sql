-- Product features: cases, alert rules, media dedup

-- Case management: group targets into investigations
CREATE TABLE IF NOT EXISTS cases (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    description TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS case_targets (
    case_id   INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    target_id INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    PRIMARY KEY (case_id, target_id)
);

CREATE TABLE IF NOT EXISTS case_notes (
    id         INTEGER PRIMARY KEY,
    case_id    INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    target_id  INTEGER REFERENCES targets(id) ON DELETE SET NULL,
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_case_targets_case ON case_targets(case_id);
CREATE INDEX IF NOT EXISTS idx_case_notes_case ON case_notes(case_id);

-- Alert rules: conditional webhooks
CREATE TABLE IF NOT EXISTS alert_rules (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    kind        TEXT NOT NULL,      -- follower_drop|new_post|bio_change|going_dark|post_deleted
    threshold   REAL,               -- e.g. 0.10 for 10% follower drop
    webhook_url TEXT,
    enabled     INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_alert_rules_target ON alert_rules(target_id);
