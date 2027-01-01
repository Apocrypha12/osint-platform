-- SQLite schema for social media tracker

CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY,
    platform TEXT NOT NULL,
    user_id TEXT NOT NULL,
    username TEXT NOT NULL,
    display_name TEXT,
    bio TEXT,
    avatar_url TEXT,
    follower_count INTEGER,
    following_count INTEGER,
    post_count INTEGER,
    is_private BOOLEAN DEFAULT 0,
    raw_data TEXT,  -- JSON
    fetched_at TIMESTAMP NOT NULL,
    UNIQUE(platform, user_id)
);

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY,
    platform TEXT NOT NULL,
    post_id TEXT NOT NULL,
    author_id TEXT NOT NULL,
    url TEXT NOT NULL,
    caption TEXT,
    media_urls TEXT,  -- JSON list
    like_count INTEGER,
    comment_count INTEGER,
    taken_at TIMESTAMP,
    raw_data TEXT,  -- JSON
    fetched_at TIMESTAMP NOT NULL,
    UNIQUE(platform, post_id)
);

CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY,
    platform TEXT NOT NULL,
    comment_id TEXT NOT NULL,
    post_id TEXT NOT NULL,
    author_id TEXT NOT NULL,
    author_username TEXT,
    text TEXT,
    like_count INTEGER,
    created_at TIMESTAMP,
    raw_data TEXT,  -- JSON
    fetched_at TIMESTAMP NOT NULL,
    UNIQUE(platform, comment_id)
);

CREATE TABLE IF NOT EXISTS follower_snapshots (
    id INTEGER PRIMARY KEY,
    profile_id INTEGER NOT NULL,
    platform TEXT NOT NULL,
    username TEXT NOT NULL,
    snapshot_json TEXT NOT NULL,  -- JSON list of FollowerRecord dicts
    taken_at TIMESTAMP NOT NULL,
    FOREIGN KEY(profile_id) REFERENCES profiles(id)
);

CREATE TABLE IF NOT EXISTS follow_events (
    id INTEGER PRIMARY KEY,
    profile_id INTEGER NOT NULL,
    platform TEXT NOT NULL,
    username TEXT NOT NULL,
    event_type TEXT NOT NULL,  -- 'followed' or 'unfollowed'
    user_id TEXT NOT NULL,
    follower_username TEXT,
    follower_display_name TEXT,
    follower_avatar_url TEXT,
    detected_at TIMESTAMP NOT NULL,
    FOREIGN KEY(profile_id) REFERENCES profiles(id)
);

CREATE INDEX IF NOT EXISTS ix_profiles_platform_user_id ON profiles(platform, user_id);
CREATE INDEX IF NOT EXISTS ix_posts_platform_post_id ON posts(platform, post_id);
CREATE INDEX IF NOT EXISTS ix_follow_events_profile_detected ON follow_events(profile_id, detected_at DESC);
CREATE INDEX IF NOT EXISTS ix_follower_snapshots_profile ON follower_snapshots(profile_id, taken_at DESC);
