"""
Follower and post tracking: poll → diff → emit events → persist.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

from adapter import Capability
from db import connect, utcnow_iso


class FollowerTracker:
    """Track followers and posts for a target, emit follow/post events."""

    def __init__(self, db_path: Path, adapter, platform: str, username: str):
        self.db_path = db_path
        self.platform = platform
        self.username = username
        self.adapter = adapter

    # -- polling helpers ---------------------------------------------------
    def _start_run(self, conn, target_id, kind="poll"):
        """Create a scrape_runs row, return run_id."""
        now = utcnow_iso()
        cur = conn.execute(
            """INSERT INTO scrape_runs (target_id, platform, kind, started_at)
               VALUES (?, ?, ?, ?)""",
            (target_id, self.platform, kind, now),
        )
        return cur.lastrowid

    def _finish_run(self, conn, run_id, status, items_count, error=None):
        """Update scrape_runs with result."""
        now = utcnow_iso()
        conn.execute(
            """UPDATE scrape_runs SET status=?, items_count=?, finished_at=?, error=?
               WHERE id=?""",
            (status, items_count, now, error, run_id),
        )

    def _upsert_target(self, conn, profile):
        """Ensure target exists, return target_id."""
        conn.execute(
            """INSERT OR IGNORE INTO targets (platform, username, user_id, added_at)
               VALUES (?, ?, ?, ?)""",
            (self.platform, self.username, profile.user_id, utcnow_iso()),
        )
        conn.execute(
            "UPDATE targets SET user_id=? WHERE platform=? AND username=?",
            (profile.user_id, self.platform, self.username),
        )
        row = conn.execute(
            "SELECT id FROM targets WHERE platform=? AND username=?",
            (self.platform, self.username),
        ).fetchone()
        return row["id"]

    # -- profile -----------------------------------------------------------
    def poll_profile(self) -> dict:
        """Fetch the profile and save a snapshot."""
        conn = connect(self.db_path)
        target = conn.execute(
            "SELECT id FROM targets WHERE platform=? AND username=?",
            (self.platform, self.username),
        ).fetchone()
        run_id = self._start_run(conn, target["id"] if target else None, "profile")
        conn.commit()  # release the write lock while the network request runs
        try:
            profile = self.adapter.get_profile(self.username)
            target_id = self._upsert_target(conn, profile)
            conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))
            conn.execute(
                """INSERT INTO profile_snapshots
                   (target_id, platform, user_id, username, display_name, bio,
                    avatar_url, follower_count, following_count, post_count, is_private,
                    raw_json, captured_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    target_id, self.platform, profile.user_id, profile.username,
                    profile.display_name, profile.bio, profile.avatar_url,
                    profile.follower_count, profile.following_count, profile.post_count,
                    profile.is_private, json.dumps(profile.raw), utcnow_iso(),
                ),
            )
            self._finish_run(conn, run_id, "ok", 1)
            conn.commit()
            return {"followers": profile.follower_count, "posts": profile.post_count}
        except Exception as e:
            self._finish_run(conn, run_id, "error", 0, str(e))
            conn.commit()
            raise
        finally:
            conn.close()

    # -- followers ---------------------------------------------------------
    def poll(self) -> dict:
        """Poll followers: fetch → load prev snapshot → diff → emit events."""
        conn = connect(self.db_path)
        run_id = self._start_run(conn, None, "followers")
        try:
            profile = self.adapter.get_profile(self.username)
            target_id = self._upsert_target(conn, profile)
            conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))

            now = utcnow_iso()

            # Fetch followers
            followers = self.adapter.get_followers(profile)
            self._save_snapshot(conn, target_id, followers, now)

            # Load last complete snapshot
            prev = self._load_last_complete_snapshot(conn, target_id)

            # Diff and emit events
            events = self._diff_followers(target_id, prev, followers)
            for event in events:
                conn.execute(
                    """INSERT INTO follow_events
                       (target_id, platform, user_id, username, event, detected_at, url)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (target_id, self.platform, event["user_id"], event["username"],
                     event["event"], now, f"https://{self.platform}.com/{event['username']}"),
                )

            self._finish_run(conn, run_id, "ok", len(followers))
            conn.commit()
            return {"followers": len(followers), "events": len(events)}
        except Exception as e:
            self._finish_run(conn, run_id, "error", 0, repr(e))
            conn.commit()
            raise
        finally:
            conn.close()

    def _save_snapshot(self, conn, target_id, followers, now):
        """Save a follower snapshot (all members in separate rows)."""
        complete = len(followers) >= self._get_follower_count(conn, target_id)
        cur = conn.execute(
            """INSERT INTO follower_snapshots
               (target_id, platform, captured_at, complete, raw_json)
               VALUES (?, ?, ?, ?, ?)""",
            (target_id, self.platform, now, 1 if complete else 0, "{}"),
        )
        snapshot_id = cur.lastrowid
        for f in followers:
            conn.execute(
                """INSERT INTO follower_members
                   (snapshot_id, user_id, username, display_name, avatar_url)
                   VALUES (?, ?, ?, ?, ?)""",
                (snapshot_id, f.user_id, f.username, f.display_name, f.avatar_url),
            )

    def _load_last_complete_snapshot(self, conn, target_id) -> list:
        """Load the most recent complete follower snapshot."""
        snap = conn.execute(
            """SELECT id FROM follower_snapshots
               WHERE target_id=? AND complete=1
               ORDER BY captured_at DESC LIMIT 1""",
            (target_id,),
        ).fetchone()
        if not snap:
            return []
        members = conn.execute(
            "SELECT user_id, username FROM follower_members WHERE snapshot_id=?",
            (snap["id"],),
        ).fetchall()
        return [{"user_id": m["user_id"], "username": m["username"]} for m in members]

    def _get_follower_count(self, conn, target_id) -> int:
        """Get profile follower_count from most recent snapshot."""
        row = conn.execute(
            """SELECT follower_count FROM profile_snapshots
               WHERE target_id=? ORDER BY captured_at DESC LIMIT 1""",
            (target_id,),
        ).fetchone()
        return row["follower_count"] or 0 if row else 0

    def _diff_followers(self, target_id, prev, curr) -> list[dict]:
        """Diff follower lists, emit events."""
        prev_ids = {f["user_id"] for f in prev}
        curr_ids = {f["user_id"] for f in curr}
        events = []
        for uid in curr_ids - prev_ids:
            u = next((f for f in curr if f.user_id == uid), None)
            events.append({"event": "follow", "user_id": uid, "username": u.username if u else uid})
        for uid in prev_ids - curr_ids:
            u = next((f for f in prev if f["user_id"] == uid), None)
            events.append({"event": "unfollow", "user_id": uid, "username": u["username"] if u else uid})
        return events

    # -- shared post recording -----------------------------------------------
    def _record_posts(
        self, conn, target_id: int, posts, *, source: str, event: str
    ) -> tuple[list[str], bool]:
        """Insert posts, emit events for genuinely new ones.

        Returns (new_post_ids, baseline). baseline=True means this was the
        first pass for this source — rows are recorded but no events fire.
        """
        now = utcnow_iso()
        baseline = (
            conn.execute(
                "SELECT COUNT(*) AS n FROM posts WHERE target_id=? AND source=?",
                (target_id, source),
            ).fetchone()["n"]
            == 0
        )

        new_ids: list[str] = []
        for p in posts:
            taken = p.taken_at.isoformat() if hasattr(p, "taken_at") and p.taken_at else None
            cur = conn.execute(
                """INSERT OR IGNORE INTO posts
                   (target_id, platform, post_id, url, caption, like_count,
                    comment_count, taken_at, first_seen_at, last_seen_at,
                    raw_json, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    target_id,
                    self.platform,
                    p.post_id,
                    p.url,
                    p.caption,
                    p.like_count if hasattr(p, "like_count") else None,
                    p.comment_count if hasattr(p, "comment_count") else None,
                    taken,
                    now,
                    now,
                    json.dumps(p.raw),
                    source,
                ),
            )
            if cur.rowcount == 1:  # genuinely new
                if not baseline:
                    conn.execute(
                        """INSERT OR IGNORE INTO post_events
                           (target_id, platform, post_id, event, detected_at, url, caption)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (target_id, self.platform, p.post_id, event, now, p.url, p.caption),
                    )
                    new_ids.append(p.post_id)
            else:  # already known — refresh engagement metrics
                conn.execute(
                    """UPDATE posts SET last_seen_at=?, like_count=?, comment_count=?
                       WHERE platform=? AND post_id=?""",
                    (
                        now,
                        p.like_count if hasattr(p, "like_count") else None,
                        p.comment_count if hasattr(p, "comment_count") else None,
                        self.platform,
                        p.post_id,
                    ),
                )
        return new_ids, baseline

    # -- posts (regular feed) -----------------------------------------------
    def poll_posts(self) -> dict:
        """Poll posts: fetch → save with baseline guard → emit new_post events."""
        conn = connect(self.db_path)
        run_id = self._start_run(conn, None, "posts")
        try:
            profile = self.adapter.get_profile(self.username)
            target_id = self._upsert_target(conn, profile)
            conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))

            posts = list(self.adapter.get_posts(profile))
            new_ids, baseline = self._record_posts(conn, target_id, posts, source="feed", event="new_post")

            self._finish_run(conn, run_id, "ok", len(posts))
            conn.commit()
            return {"posts": len(posts), "new": len(new_ids), "baseline": baseline}
        except Exception as e:
            self._finish_run(conn, run_id, "error", 0, repr(e))
            conn.commit()
            raise
        finally:
            conn.close()

    # -- collab posts -------------------------------------------------------
    def poll_collab(self) -> dict:
        """Poll collab posts: fetch → save with baseline guard → emit new_collab events."""
        conn = connect(self.db_path)
        run_id = self._start_run(conn, None, "collab_posts")
        try:
            profile = self.adapter.get_profile(self.username)
            target_id = self._upsert_target(conn, profile)
            conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))

            posts = self.adapter.get_collab_posts(self.username)
            new_ids, baseline = self._record_posts(conn, target_id, posts, source="collab", event="new_collab")

            self._finish_run(conn, run_id, "ok", len(posts))
            conn.commit()
            return {"collab_posts": len(posts), "new": len(new_ids), "baseline": baseline}
        except Exception as e:
            self._finish_run(conn, run_id, "error", 0, repr(e))
            conn.commit()
            raise
        finally:
            conn.close()

    # -- unified poll -------------------------------------------------------
    def poll_all(self) -> dict:
        """Profile first (failure aborts the poll), then each supported pass independently."""
        out: dict = {"profile": self.poll_profile()}
        for name, fn, cap in (
            ("followers", self.poll, Capability.FOLLOWERS),
            ("posts", self.poll_posts, Capability.POSTS),
            ("collab", self.poll_collab, Capability.COLLAB_POSTS),
        ):
            if not self.adapter.supports(cap):
                continue
            try:
                out[name] = fn()
            except Exception as e:
                out[name] = {"error": repr(e)}
        return out
