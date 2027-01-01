-- Complete OSINT scraper schema

CREATE TABLE IF NOT EXISTS targets (
    id          INTEGER PRIMARY KEY,
    platform    TEXT NOT NULL,
    username    TEXT NOT NULL,
    user_id     TEXT,
    status      TEXT DEFAULT 'active' CHECK (status IN ('active', 'restricted', 'rate_limited', 'not_found', 'deleted')),
    added_at    TEXT NOT NULL,
    provider_override TEXT,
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
    url         TEXT,
    direction   TEXT NOT NULL DEFAULT 'followers'
);

-- Current lists: 'followers' follow the target, 'following' are followed by it
CREATE TABLE IF NOT EXISTS follow_members (
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    direction       TEXT NOT NULL CHECK (direction IN ('followers', 'following')),
    user_id         TEXT NOT NULL,
    username        TEXT NOT NULL,
    first_seen_at   TEXT NOT NULL,
    missing_since   TEXT,
    PRIMARY KEY (target_id, direction, user_id)
);

CREATE TABLE IF NOT EXISTS follow_checks (
    id          INTEGER PRIMARY KEY,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    direction   TEXT NOT NULL,
    complete    INTEGER NOT NULL,
    count       INTEGER NOT NULL,
    checked_at  TEXT NOT NULL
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

-- Sentiment analysis (Feature 2)
CREATE TABLE IF NOT EXISTS comment_sentiment (
    id              INTEGER PRIMARY KEY,
    comment_id      INTEGER NOT NULL UNIQUE REFERENCES comments(id) ON DELETE CASCADE,
    sentiment       TEXT CHECK (sentiment IN ('positive', 'negative', 'neutral')),
    confidence      REAL,
    analyzed_at     TEXT NOT NULL
);

-- AI Insights (Feature 1)
CREATE TABLE IF NOT EXISTS user_insights (
    id              INTEGER PRIMARY KEY,
    target_id       INTEGER NOT NULL UNIQUE REFERENCES targets(id) ON DELETE CASCADE,
    platform        TEXT NOT NULL,
    username        TEXT,
    mbti            TEXT,
    persona         TEXT,
    lifestyle       TEXT,
    location        TEXT,
    interests       TEXT,
    patterns        TEXT,
    engaged_accounts TEXT,
    psychological_profile TEXT,
    income_indicator TEXT,
    spending_indicator TEXT,
    raw_json        TEXT,
    generated_at    TEXT NOT NULL
);

-- Credits system (Feature 5)
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY,
    email           TEXT UNIQUE NOT NULL,
    name            TEXT,
    stripe_customer_id TEXT,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_credits (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    credits_balance INTEGER DEFAULT 0,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS credit_transactions (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action_type     TEXT NOT NULL,
    credits_used    INTEGER NOT NULL,
    stripe_charge_id TEXT,
    created_at      TEXT NOT NULL
);

-- SEO pages metadata (Feature 3)
CREATE TABLE IF NOT EXISTS seo_pages (
    id              INTEGER PRIMARY KEY,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    page_type       TEXT NOT NULL CHECK (page_type IN ('profile', 'posts', 'followers')),
    slug            TEXT NOT NULL,
    title           TEXT,
    description     TEXT,
    generated_at    TEXT NOT NULL,
    UNIQUE(target_id, page_type)
);

-- Hashtag suggestions cache (Feature 4)
CREATE TABLE IF NOT EXISTS hashtag_suggestions (
    id              INTEGER PRIMARY KEY,
    category        TEXT NOT NULL,
    hashtags        TEXT NOT NULL,
    cached_at       TEXT NOT NULL
);

-- Bypass attempt logging
CREATE TABLE IF NOT EXISTS bypass_attempts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    target_id       INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    username        TEXT NOT NULL,
    strategy        TEXT NOT NULL,
    ok              INTEGER NOT NULL,
    http_status     INTEGER,
    error           TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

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

-- Every bypass strategy tried for a restricted target
CREATE TABLE IF NOT EXISTS bypass_attempts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    target_id   INTEGER NOT NULL,
    username    TEXT NOT NULL,
    strategy    TEXT NOT NULL,
    ok          INTEGER NOT NULL,
    http_status INTEGER,
    error       TEXT,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_bypass_target ON bypass_attempts(target_id, created_at);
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
CREATE INDEX IF NOT EXISTS idx_comment_sentiment_comment ON comment_sentiment(comment_id);
CREATE INDEX IF NOT EXISTS idx_user_insights_target ON user_insights(target_id);
CREATE INDEX IF NOT EXISTS idx_user_credits_user ON user_credits(user_id);
CREATE INDEX IF NOT EXISTS idx_credit_transactions_user ON credit_transactions(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_seo_pages_target ON seo_pages(target_id);
CREATE INDEX IF NOT EXISTS idx_seo_pages_slug ON seo_pages(slug);
CREATE INDEX IF NOT EXISTS idx_bypass_target ON bypass_attempts(target_id, created_at DESC);
-- A repeated payment notice must not add the credits twice
CREATE UNIQUE INDEX IF NOT EXISTS idx_credit_transactions_charge ON credit_transactions(stripe_charge_id);

CREATE TABLE IF NOT EXISTS evidence_runs (
    id          INTEGER PRIMARY KEY,
    seed        TEXT NOT NULL,
    provider    TEXT NOT NULL,
    ran_at      TEXT NOT NULL,
    ok          INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence_links (
    id          INTEGER PRIMARY KEY,
    seed        TEXT NOT NULL,
    a           TEXT NOT NULL,
    relation    TEXT NOT NULL,
    b           TEXT NOT NULL,
    status      TEXT NOT NULL,
    provider    TEXT NOT NULL,
    source      TEXT,
    first_run   INTEGER NOT NULL,
    last_run    INTEGER NOT NULL,
    UNIQUE (seed, a, relation, b, provider)
);
