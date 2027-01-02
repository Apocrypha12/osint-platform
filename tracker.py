"""
Follower and post tracking: poll → diff → emit events → persist.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path

import requests

from adapter import Capability
from db import connect, utcnow_iso
from models import Profile
from adapters.public_page import ProfileUnavailable
from registry import PROVIDERS
from adapters.backoff import next_poll_at
from adapters.bypass_log import disabled_strategies, log_attempts


class FollowerTracker:
    """Track followers and posts for a target, emit follow/post events."""

    def __init__(self, db_path: Path, adapter, platform: str, username: str, save_media: bool = True):
        self.save_media = save_media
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

    def _set_target_status(self, conn, target_id: int, status: str, base_interval_seconds: int = 3600):
        """Set target status and compute next poll time based on status."""
        row = conn.execute(
            "SELECT interval_seconds FROM target_schedule WHERE target_id=?", (target_id,)
        ).fetchone()
        base_interval_seconds = row["interval_seconds"] if row else base_interval_seconds
        next_due = next_poll_at(status, datetime.now(timezone.utc), base_interval_seconds)
        conn.execute(
            "UPDATE targets SET status=? WHERE id=?",
            (status, target_id)
        )
        # Ensure target_schedule row exists, then update next_due_at
        conn.execute(
            """INSERT OR IGNORE INTO target_schedule (target_id, interval_seconds, created_at)
               VALUES (?, ?, ?)""",
            (target_id, base_interval_seconds, utcnow_iso())
        )
        conn.execute(
            "UPDATE target_schedule SET next_due_at=? WHERE target_id=?",
            (next_due.isoformat(), target_id)
        )

    # -- profile -----------------------------------------------------------
    def poll_profile(self) -> dict:
        """Fetch the profile and save a snapshot."""
        conn = connect(self.db_path)
        target = conn.execute(
            "SELECT id, provider_override FROM targets WHERE platform=? AND username=?",
            (self.platform, self.username),
        ).fetchone()
        run_id = self._start_run(conn, target["id"] if target else None, "profile")
        conn.commit()  # release the write lock while the network request runs
        try:
            adapter = self.adapter
            if target and target["provider_override"]:
                adapter = PROVIDERS[target["provider_override"]](Path("sessions"))
            if self.platform == "instagram" and hasattr(adapter, "fetch_profile_status"):
                return self._poll_profile_with_status(conn, run_id)
            profile = adapter.get_profile(self.username)
            target_id = self._upsert_target(conn, profile)
            conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))
            self._set_target_status(conn, target_id, "active")
            self._save_profile_snapshot(conn, target_id, profile)
            self._finish_run(conn, run_id, "ok", 1)
            conn.commit()
            return {"followers": profile.follower_count, "posts": profile.post_count}
        except Exception as e:
            if target and isinstance(e, ProfileUnavailable):
                self._set_target_status(conn, target["id"], "not_found")
            self._finish_run(conn, run_id, "error", 0, str(e))
            conn.commit()
            raise
        finally:
            conn.close()

    def _poll_profile_with_status(self, conn, run_id) -> dict:
        result = self.adapter.fetch_profile_status(self.username, disabled=disabled_strategies(conn))
        status = result["status"]
        if status == "error":
            raise RuntimeError(result.get("error") or "Instagram request failed")

        if status == "ok":
            profile = result["user"]
            target_id = self._upsert_target(conn, profile)
            conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))
            log_attempts(conn, target_id, self.username, result.get("attempts", []))
            self._set_target_status(conn, target_id, "active")
            self._save_profile_snapshot(conn, target_id, profile)
            self._finish_run(conn, run_id, "ok", 1)
            conn.commit()
            return {"followers": profile.follower_count, "posts": profile.post_count}

        conn.execute(
            "INSERT OR IGNORE INTO targets (platform, username, user_id, added_at) VALUES (?, ?, ?, ?)",
            (self.platform, self.username, None, utcnow_iso()),
        )
        target_id = conn.execute(
            "SELECT id FROM targets WHERE platform=? AND username=?",
            (self.platform, self.username),
        ).fetchone()["id"]
        conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?", (target_id, run_id))
        log_attempts(conn, target_id, self.username, result.get("attempts", []))
        self._set_target_status(conn, target_id, status)
        raise RuntimeError(f"Profile is {status}")

    def _save_profile_snapshot(self, conn, target_id, profile) -> None:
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
        self, conn, target_id: int, posts, *, source: str, event: str, baseline: bool | None = None
    ) -> tuple[list[str], bool]:
        """Insert posts, emit events for genuinely new ones.

        Returns (new_post_ids, baseline). baseline=True means this was the
        first pass for this source — rows are recorded but no events fire.
        """
        now = utcnow_iso()
        if baseline is None:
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
                    "{}",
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
                    """UPDATE posts SET last_seen_at=?, like_count=COALESCE(?, like_count), comment_count=COALESCE(?, comment_count)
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
    def poll_posts(self, limit: int | None = None) -> dict:
        """Save every post, or the newest ones up to a limit, one commit each so progress survives an interruption.

        Once a full pass has finished and every post has its media, later runs stop at
        the first post already saved. posts.media_urls lists the saved files.
        """
        conn = connect(self.db_path)
        target = conn.execute(
            "SELECT id, user_id, provider_override FROM targets WHERE platform=? AND username=?",
            (self.platform, self.username),
        ).fetchone()
        target_id = target["id"]
        # A limited run leaves older posts out, so a later full run must not stop at its posts.
        kind = "recent_posts" if limit else "posts"
        caught_up = conn.execute(
            "SELECT 1 FROM scrape_runs WHERE target_id=? AND kind IN ('posts', ?) AND status='ok'",
            (target_id, kind),
        ).fetchone() is not None
        has_all_media = not self.save_media or conn.execute(
            "SELECT 1 FROM posts WHERE target_id=? AND media_urls IS NULL", (target_id,)
        ).fetchone() is None
        run_id = self._start_run(conn, target_id, kind)
        conn.commit()
        newest = conn.execute("SELECT MAX(taken_at) AS at FROM posts WHERE target_id=?", (target_id,)).fetchone()["at"]
        seen = new = 0
        try:
            adapter = self.adapter
            if target["provider_override"]:
                adapter = PROVIDERS[target["provider_override"]](Path("sessions"))
            short_list = getattr(adapter, "short_list", False)
            profile = Profile(platform=self.platform, user_id=target["user_id"], username=self.username)
            for post in islice(adapter.get_posts(profile), limit):
                row = conn.execute(
                    "SELECT media_urls FROM posts WHERE platform=? AND post_id=?",
                    (self.platform, post.post_id),
                ).fetchone()
                known = row is not None
                files = json.loads(row["media_urls"]) if known and row["media_urls"] else None
                if files is None and self.save_media:
                    files = adapter.save_media(post, self._media_folder()) if hasattr(adapter, "save_media") else self._save_media(post)
                # An older post that only now turned up is not news.
                found_late = short_list and newest and post.taken_at and post.taken_at.isoformat() < newest
                self._record_posts(
                    conn, target_id, [post], source="feed", event="new_post", baseline=not caught_up or bool(found_late)
                )
                if files is not None:
                    conn.execute(
                        "UPDATE posts SET media_urls=? WHERE platform=? AND post_id=?",
                        (json.dumps(files), self.platform, post.post_id),
                    )
                conn.commit()
                seen += 1
                new += not known
                if caught_up and has_all_media and known and not post.is_pinned and not short_list:
                    break
            self._finish_run(conn, run_id, "ok", new)
            conn.commit()
            return {"checked": seen, "new": new}
        except Exception as e:
            self._finish_run(conn, run_id, "error", new, str(e))
            conn.commit()
            raise
        finally:
            conn.close()

    def poll_new_posts(self) -> dict:
        """Get new posts once the profile counts more than before, for targets whose posts were collected already."""
        conn = connect(self.db_path)
        try:
            target = conn.execute(
                "SELECT id, provider_override FROM targets WHERE platform=? AND username=?",
                (self.platform, self.username),
            ).fetchone()
            if target["provider_override"] or getattr(self.adapter, "paid", False):
                return {"skipped": "each request is paid"}
            last = conn.execute(
                """SELECT MAX(started_at) AS at FROM scrape_runs
                   WHERE target_id=? AND kind IN ('posts', 'recent_posts') AND status='ok'""",
                (target["id"],),
            ).fetchone()["at"]
            if last is None:
                return {"skipped": "posts not collected yet"}
            counts = conn.execute(
                """SELECT post_count, captured_at FROM profile_snapshots
                   WHERE target_id=? AND post_count IS NOT NULL ORDER BY id DESC""",
                (target["id"],),
            ).fetchall()
        finally:
            conn.close()
        if not counts:  # Snapchat does not say how many posts there are
            return self.poll_posts(limit=50)
        # The previous count catches a new post after an old one was deleted; the older one, a fetch that failed.
        earlier = [row["post_count"] for row in counts[1:2]]
        earlier += [row["post_count"] for row in counts if row["captured_at"] <= last][:1]
        if earlier and counts[0]["post_count"] <= min(earlier):
            return {"new": 0}
        return self.poll_posts(limit=50)

    def _media_folder(self) -> Path:
        folder = Path(self.db_path).parent / "media" / self.platform
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def _save_media(self, post) -> list[str] | None:
        """Keep local copies, because the platform's links expire.

        Returns the file names, or None if any download failed so a later run retries.
        """
        folder = self._media_folder()
        files = []
        try:
            cover = folder / f"{post.post_id}.jpg"
            if post.cover_url and not cover.exists():
                cover.write_bytes(self._get(post.cover_url).content)
            for number, url in enumerate(post.media_urls or [], 1):
                response = self._get(url)
                is_video = response.headers["content-type"].startswith("video/")
                name = f"{post.post_id}_{number}.{'mp4' if is_video else 'jpg'}"
                (folder / name).write_bytes(response.content)
                files.append(name)
        except requests.RequestException as e:
            print(f"  Media for {post.post_id} not saved: {e}")
            return None
        return files

    @staticmethod
    def _get(url: str) -> requests.Response:
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        return response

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
            ("posts", self.poll_new_posts, Capability.POSTS),
            ("collab", self.poll_collab, Capability.COLLAB_POSTS),
        ):
            if not self.adapter.supports(cap):
                continue
            try:
                out[name] = fn()
            except Exception as e:
                out[name] = {"error": repr(e)}
        return out
