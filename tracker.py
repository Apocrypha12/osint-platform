from __future__ import annotations
import sqlite3
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from dataclasses import asdict

from adapter import PlatformAdapter, NotSupported, AuthRequired, Capability
from models import Profile, FollowerRecord
from diff import diff_followers, FollowDelta
from registry import get_adapter

log = logging.getLogger(__name__)


class Tracker:
    def __init__(self, db_path: Path, session_dir: Path):
        self.db_path = Path(db_path)
        self.session_dir = Path(session_dir)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            with open(Path(__file__).parent / "schema.sql") as f:
                conn.executescript(f.read())
            conn.commit()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # --- profile cache ---------------------------------------------------
    def _save_profile(self, profile: Profile) -> int:
        """Insert or update profile; return id."""
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO profiles
                (platform, user_id, username, display_name, bio, avatar_url,
                 follower_count, following_count, post_count, is_private, raw_data, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(platform, user_id) DO UPDATE SET
                    username = excluded.username,
                    display_name = excluded.display_name,
                    bio = excluded.bio,
                    avatar_url = excluded.avatar_url,
                    follower_count = excluded.follower_count,
                    following_count = excluded.following_count,
                    post_count = excluded.post_count,
                    is_private = excluded.is_private,
                    raw_data = excluded.raw_data,
                    fetched_at = excluded.fetched_at
                RETURNING id
                """,
                (
                    profile.platform,
                    profile.user_id,
                    profile.username,
                    profile.display_name,
                    profile.bio,
                    profile.avatar_url,
                    profile.follower_count,
                    profile.following_count,
                    profile.post_count,
                    profile.is_private,
                    json.dumps(profile.raw),
                    profile.fetched_at.isoformat(),
                ),
            )
            conn.commit()
            return c.fetchone()[0]

    def _get_profile_id(self, platform: str, user_id: str) -> int | None:
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute(
                "SELECT id FROM profiles WHERE platform = ? AND user_id = ?",
                (platform, user_id),
            )
            row = c.fetchone()
            return row[0] if row else None

    # --- follower snapshots & diffs -----------------------------------
    def _save_snapshot(
        self, profile_id: int, platform: str, username: str, followers: list[FollowerRecord]
    ) -> None:
        """Save a follower snapshot."""
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO follower_snapshots
                (profile_id, platform, username, snapshot_json, taken_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    platform,
                    username,
                    json.dumps([asdict(f) for f in followers]),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()

    def _load_last_snapshot(self, profile_id: int) -> list[FollowerRecord] | None:
        """Load the most recent follower snapshot for a profile."""
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT snapshot_json FROM follower_snapshots
                WHERE profile_id = ?
                ORDER BY taken_at DESC
                LIMIT 1
                """,
                (profile_id,),
            )
            row = c.fetchone()
            if not row:
                return None
            return [
                FollowerRecord(
                    platform=f["platform"],
                    user_id=f["user_id"],
                    username=f.get("username"),
                    display_name=f.get("display_name"),
                    avatar_url=f.get("avatar_url"),
                    raw=f.get("raw", {}),
                )
                for f in json.loads(row[0])
            ]

    def _record_follow_events(
        self, profile_id: int, platform: str, username: str, delta: FollowDelta
    ) -> None:
        """Record follow/unfollow events."""
        with self._get_conn() as conn:
            c = conn.cursor()
            for follower in delta.unfollowed:
                c.execute(
                    """
                    INSERT INTO follow_events
                    (profile_id, platform, username, event_type, user_id,
                     follower_username, follower_display_name, follower_avatar_url, detected_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        profile_id,
                        platform,
                        username,
                        "unfollowed",
                        follower.user_id,
                        follower.username,
                        follower.display_name,
                        follower.avatar_url,
                        delta.detected_at.isoformat(),
                    ),
                )
            for follower in delta.followed:
                c.execute(
                    """
                    INSERT INTO follow_events
                    (profile_id, platform, username, event_type, user_id,
                     follower_username, follower_display_name, follower_avatar_url, detected_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        profile_id,
                        platform,
                        username,
                        "followed",
                        follower.user_id,
                        follower.username,
                        follower.display_name,
                        follower.avatar_url,
                        delta.detected_at.isoformat(),
                    ),
                )
            conn.commit()

    # --- track a single profile ------------------------------------------
    def track_followers(
        self,
        platform: str,
        username: str,
        adapter_config: dict | None = None,
    ) -> FollowDelta | None:
        """
        Fetch current followers, diff against last snapshot, record events, save new snapshot.
        Returns the diff or None if followers aren't supported.
        """
        if platform not in ["instagram", "tiktok", "threads", "snapchat"]:
            raise ValueError(f"Unknown platform: {platform}")

        adapter = get_adapter(platform, self.session_dir, adapter_config)

        # Auth
        if not adapter.authenticate():
            log.error(f"{platform}: failed to authenticate")
            return None

        # Check capability
        if not adapter.supports(Capability.FOLLOWERS):
            log.warning(f"{platform}: followers not supported")
            return None

        try:
            # Fetch profile
            profile = adapter.get_profile(username)
            profile_id = self._save_profile(profile)

            # Fetch current followers
            log.info(f"Fetching {platform}/{username} followers...")
            curr_followers = adapter.get_followers(profile)
            log.info(f"Got {len(curr_followers)} followers")

            # Load last snapshot
            prev_followers = self._load_last_snapshot(profile_id)
            if prev_followers is None:
                log.info(f"No previous snapshot; saving baseline of {len(curr_followers)}")
                self._save_snapshot(profile_id, platform, username, curr_followers)
                return None

            # Diff
            delta = diff_followers(prev_followers, curr_followers)
            log.info(
                f"Delta: +{len(delta.followed)} followed, -{len(delta.unfollowed)} unfollowed"
            )

            # Record events
            if delta.followed or delta.unfollowed:
                self._record_follow_events(profile_id, platform, username, delta)

            # Save new snapshot
            self._save_snapshot(profile_id, platform, username, curr_followers)

            return delta

        except AuthRequired as e:
            log.error(f"{platform}/{username}: {e}")
            return None
        except NotSupported as e:
            log.warning(f"{platform}/{username}: {e}")
            return None

    # --- bulk tracking ---------------------------------------------------
    def track_all(self, targets: list[tuple[str, str]], adapter_configs: dict | None = None):
        """
        Track followers for a list of (platform, username) targets.
        adapter_configs: dict of {platform: config_dict}
        """
        adapter_configs = adapter_configs or {}
        for platform, username in targets:
            try:
                delta = self.track_followers(platform, username, adapter_configs.get(platform))
                if delta:
                    log.info(f"{platform}/{username}: {len(delta.followed)} new, {len(delta.unfollowed)} lost")
            except Exception as e:
                log.exception(f"Error tracking {platform}/{username}: {e}")

    # --- query recent events ---------------------------------------------------
    def get_recent_events(
        self, platform: str, username: str, hours: int = 24
    ) -> list[dict]:
        """Get follow/unfollow events for a profile in the last N hours."""
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT event_type, follower_username, follower_display_name, detected_at
                FROM follow_events
                WHERE platform = ? AND username = ?
                  AND detected_at > datetime('now', '-' || ? || ' hours')
                ORDER BY detected_at DESC
                """,
                (platform, username, hours),
            )
            return [dict(row) for row in c.fetchall()]

    def get_all_events(self, platform: str, username: str) -> list[dict]:
        """Get all follow/unfollow events for a profile."""
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT event_type, follower_username, follower_display_name, detected_at
                FROM follow_events
                WHERE platform = ? AND username = ?
                ORDER BY detected_at DESC
                """,
                (platform, username),
            )
            return [dict(row) for row in c.fetchall()]
