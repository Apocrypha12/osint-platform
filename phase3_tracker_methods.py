"""Phase 3 tracker methods: profile diff and deleted post detection."""
from datetime import datetime, timezone


def _now_iso() -> str:
    """Current UTC time as ISO 8601."""
    return datetime.now(timezone.utc).isoformat()


def _diff_profile(self, conn, target_id: int, profile) -> list[dict]:
    """Detect profile field changes (bio, avatar, display_name).

    Returns list of changes: [{"field": "...", "old": "...", "new": "..."}]
    """
    prev = conn.execute(
        "SELECT bio, avatar_url, display_name FROM profile_snapshots "
        "WHERE target_id=? ORDER BY captured_at DESC LIMIT 1",
        (target_id,),
    ).fetchone()
    if prev is None:
        return []  # baseline — no previous snapshot to compare

    changes = []
    for field, old, new in (
        ("bio", prev["bio"], profile.bio),
        ("avatar_url", prev["avatar_url"], profile.avatar_url),
        ("display_name", prev["display_name"], profile.display_name),
    ):
        if old != new:
            changes.append({"field": field, "old": old, "new": new})
    return changes


def _record_profile_changes(self, conn, target_id: int, changes: list[dict]) -> None:
    """Record profile field changes to profile_events."""
    now = _now_iso()
    for c in changes:
        conn.execute(
            """INSERT OR IGNORE INTO profile_events
                   (target_id, field, old_value, new_value, detected_at)
               VALUES (?, ?, ?, ?, ?)""",
            (target_id, c["field"], c["old"], c["new"], now),
        )


def _detect_deleted_posts(self, conn, target_id: int,
                          platform: str, source: str,
                          posts: list) -> None:
    """Mark posts as deleted if they're no longer in feed.

    Compares current poll against existing posts table.
    Respects baseline guard: nothing deleted on first poll.
    """
    # Fetch existing post IDs for this target/source
    existing = {
        r["post_id"]
        for r in conn.execute(
            "SELECT post_id FROM posts WHERE target_id=? AND source=?",
            (target_id, source),
        )
    }

    # Current poll post IDs
    seen = {p.post_id for p in posts}

    # Mark as deleted: was there, no longer is
    now = _now_iso()
    for pid in existing - seen:
        # Update posts table
        conn.execute(
            "UPDATE posts SET deleted_at=? WHERE platform=? AND post_id=?",
            (now, platform, pid),
        )

        # Emit post_deleted event
        conn.execute(
            """INSERT OR IGNORE INTO post_events
                   (target_id, platform, post_id, event, detected_at)
               VALUES (?, ?, ?, 'post_deleted', ?)""",
            (target_id, platform, pid, now),
        )


# Example integration in tracker._upsert_target:
#
# def _upsert_target(self, conn, target_id, profile):
#     ...existing profile upsert logic...
#
#     # NEW: Detect profile changes
#     changes = self._diff_profile(conn, target_id, profile)
#     if changes:
#         self._record_profile_changes(conn, target_id, changes)
#
#     conn.commit()
#
#
# Example integration in tracker.poll_posts:
#
# def poll_posts(self, conn, target_id, profile):
#     ...fetch posts, insert new ones...
#
#     # NEW: Detect deleted posts
#     self._detect_deleted_posts(conn, target_id, self.platform, "feed", posts)
#
#     conn.commit()
