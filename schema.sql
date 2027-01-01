-- Complete OSINT scraper schema

CREATE TABLE IF NOT EXISTS targets (
    id          INTEGER PRIMARY KEY,
    platform    TEXT NOT NULL,
    username    TEXT NOT NULL,
    user_id     TEXT,
    added_at    TEXT NOT NULL,
    UNIQUE(platform, username)
);

CREATE TABLE IF NOT EXISTS target_schedule (
    id                      INTEGER PRIMARY KEY,
    target_id               INTEGER NOT NULL UNIQUE REFERENCES targets(id) ON DELETE CASCADE,
    priority                INTEGER DEFAULT 5,
    next_due_at             TEXT,
    interval_seconds        INTEGER DEFAULT 3600,
    consecutive_failures    INTEGER DEFAULT 0,
    max_backoff_hours       INTEGER DEFAULT 48,
    created_at              TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile_snapshots (
    id                  INTEGER PRIMARY KEY,
    target_id           INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform            TEXT NOT NULL,
    user_id             TEXT,
    username            TEXT,
    display_name        TEXT,
    bio                 TEXT,
    avatar_url          TEXT,
    follower_count      INTEGER,
    following_count     INTEGER,
    post_count          INTEGER,
    is_private          BOOLEAN,
    raw_json            TEXT,
    captured_at         TEXT NOT NULL,
    UNIQUE(target_id, captured_at)
);

CREATE TABLE IF NOT EXISTS follower_snapshots (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform    TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    complete    INTEGER DEFAULT 0,
    raw_json    TEXT,
    UNIQUE(target_id, captured_at)
);

CREATE TABLE IF NOT EXISTS follower_members (
    id              INTEGER PRIMARY KEY,
    snapshot_id     INTEGER NOT NULL REFERENCES follower_snapshots(id) ON DELETE CASCADE,
    user_id         TEXT NOT NULL,
    username        TEXT,
    display_name    TEXT,
    avatar_url      TEXT
);

CREATE TABLE IF NOT EXISTS follow_events (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform    TEXT NOT NULL,
    user_id     TEXT NOT NULL,
    username    TEXT,
    event       TEXT CHECK (event IN ('follow', 'unfollow')),
    detected_at TEXT NOT NULL,
    url         TEXT
);

CREATE TABLE IF NOT EXISTS posts (
    id              INTEGER PRIMARY KEY,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform        TEXT NOT NULL,
    post_id         TEXT NOT NULL,
    url             TEXT,
    caption         TEXT,
    like_count      INTEGER,
    comment_count   INTEGER,
    media_urls      TEXT,
    taken_at        TEXT,
    first_seen_at   TEXT NOT NULL,
    last_seen_at    TEXT NOT NULL,
    raw_json        TEXT,
    source          TEXT NOT NULL DEFAULT 'feed',
    UNIQUE(platform, post_id),
    CHECK (source IN ('feed', 'collab'))
);

CREATE TABLE IF NOT EXISTS post_events (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform    TEXT NOT NULL,
    post_id     TEXT NOT NULL,
    event       TEXT NOT NULL CHECK (event IN ('new_collab', 'new_post')),
    detected_at TEXT NOT NULL,
    url         TEXT,
    caption     TEXT,
    UNIQUE(target_id, platform, post_id, event)
);

CREATE TABLE IF NOT EXISTS stories (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform    TEXT NOT NULL,
    story_id    TEXT NOT NULL,
    media_urls  TEXT,
    captured_at TEXT NOT NULL,
    raw_json    TEXT,
    UNIQUE(platform, story_id)
);

CREATE TABLE IF NOT EXISTS comments (
    id              INTEGER PRIMARY KEY,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    platform        TEXT NOT NULL,
    post_id         TEXT NOT NULL,
    comment_id      TEXT NOT NULL,
    author_id       TEXT,
    author_username TEXT,
    text            TEXT,
    like_count      INTEGER,
    created_at      TEXT,
    raw_json        TEXT,
    UNIQUE(platform, comment_id)
);

CREATE TABLE IF NOT EXISTS media (
    id          INTEGER PRIMARY KEY,
    post_id     TEXT NOT NULL,
    url         TEXT NOT NULL,
    sha256      TEXT UNIQUE,
    local_path  TEXT,
    downloaded_at TEXT
);

CREATE TABLE IF NOT EXISTS identity_links (
    id              INTEGER PRIMARY KEY,
    a_platform      TEXT NOT NULL,
    a_user_id       TEXT NOT NULL,
    b_platform      TEXT NOT NULL,
    b_user_id       TEXT NOT NULL,
    confidence      REAL DEFAULT 0.5,
    evidence_json   TEXT,
    created_at      TEXT NOT NULL,
    UNIQUE(a_platform, a_user_id, b_platform, b_user_id)
);

CREATE TABLE IF NOT EXISTS scrape_runs (
    id              INTEGER PRIMARY KEY,
    target_id       INTEGER REFERENCES targets(id) ON DELETE SET NULL,
    platform        TEXT,
    kind            TEXT DEFAULT 'poll',
    status          TEXT CHECK (status IN ('ok', 'error')),
    error           TEXT,
    items_count     INTEGER DEFAULT 0,
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    duration_seconds REAL
);

-- Users and Credits System
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY,
    email           TEXT UNIQUE NOT NULL,
    created_at      TEXT NOT NULL,
    credits_balance INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS purchases (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    stripe_session_id TEXT UNIQUE NOT NULL,
    amount_credits  INTEGER NOT NULL,
    amount_cents    INTEGER NOT NULL,
    status          TEXT DEFAULT 'completed',
    purchased_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS purchase_history (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    credits_used    INTEGER NOT NULL,
    feature         TEXT NOT NULL,
    target_id       INTEGER REFERENCES targets(id),
    used_at         TEXT NOT NULL
);

-- AI Insights and Analysis
CREATE TABLE IF NOT EXISTS insights (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    mbti            TEXT,
    persona         TEXT,
    lifestyle       TEXT,
    location        TEXT,
    interests       TEXT,
    patterns        TEXT,
    engaged_accounts TEXT,
    psychological_profile TEXT,
    raw_json        TEXT,
    generated_at    TEXT NOT NULL,
    UNIQUE(user_id, target_id)
);

-- Sentiment Analysis
CREATE TABLE IF NOT EXISTS sentiment_analysis (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    comment_id      TEXT NOT NULL REFERENCES comments(id),
    sentiment_score REAL,
    sentiment_label TEXT CHECK (sentiment_label IN ('positive', 'negative', 'neutral')),
    analyzed_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sentiment_summary (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    avg_sentiment   REAL,
    positive_count  INTEGER,
    negative_count  INTEGER,
    neutral_count   INTEGER,
    top_commenter   TEXT,
    generated_at    TEXT NOT NULL,
    UNIQUE(user_id, target_id)
);

CREATE TABLE IF NOT EXISTS app_settings (
    id              INTEGER PRIMARY KEY,
    key             TEXT NOT NULL UNIQUE,
    value           TEXT,
    updated_at      TEXT NOT NULL
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_targets_platform ON targets(platform);
CREATE INDEX IF NOT EXISTS idx_profile_snapshots_target ON profile_snapshots(target_id, captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_follower_snapshots_target ON follower_snapshots(target_id, captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_follow_events_target ON follow_events(target_id, detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_follow_events_event ON follow_events(event);
CREATE INDEX IF NOT EXISTS idx_posts_target ON posts(target_id, source);
CREATE INDEX IF NOT EXISTS idx_post_events_target ON post_events(target_id, detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_post_events_event ON post_events(event);
CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id);
CREATE INDEX IF NOT EXISTS idx_stories_target ON stories(target_id, captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_scrape_runs_target ON scrape_runs(target_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_purchases_user ON purchases(user_id);
CREATE INDEX IF NOT EXISTS idx_purchases_session ON purchases(stripe_session_id);
CREATE INDEX IF NOT EXISTS idx_insights_user_target ON insights(user_id, target_id);
CREATE INDEX IF NOT EXISTS idx_sentiment_user_target ON sentiment_analysis(user_id, target_id);
CREATE INDEX IF NOT EXISTS idx_sentiment_summary_user ON sentiment_summary(user_id, target_id);
