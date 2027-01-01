"""Tracker integration for avatar updates on every profile poll.

Add this to tracker.py in _upsert_target, after target_id is resolved:
"""

from identity.avatar import _phash, download_avatar
from db import utcnow_iso


def _update_avatar_cache(self, conn, target_id: int, profile) -> None:
    """Update avatar pHash cache and history on every profile poll.

    Only downloads if avatar URL changed.
    Stores local copy + tracks history.
    """
    if not profile.avatar_url:
        return

    # Check if cache is stale
    row = conn.execute(
        "SELECT avatar_phash, avatar_phash_url FROM targets WHERE id=?",
        (target_id,),
    ).fetchone()

    cache_valid = row and row["avatar_phash"] and row["avatar_phash_url"] == profile.avatar_url

    if cache_valid:
        # Cache hit — no download needed
        return

    # Cache miss or URL changed — recompute hash
    h = _phash(profile.avatar_url)
    if not h:
        return

    # Update cache on targets
    conn.execute(
        "UPDATE targets SET avatar_phash=?, avatar_phash_url=? WHERE id=?",
        (h, profile.avatar_url, target_id),
    )

    # Record in history (first_seen_at only, no duplicate on re-seen)
    conn.execute(
        "INSERT OR IGNORE INTO avatar_history "
        "(target_id, url, phash, first_seen_at) VALUES (?, ?, ?, ?)",
        (target_id, profile.avatar_url, h, utcnow_iso()),
    )

    # Download local copy
    local_path = download_avatar(profile.avatar_url, target_id, h)
    if local_path:
        conn.execute(
            "UPDATE avatar_history SET local_path=? WHERE target_id=? AND url=?",
            (str(local_path), target_id, profile.avatar_url),
        )


def _retire_old_avatars(self, conn, target_id: int, current_url: str) -> None:
    """Mark old avatars as retired when target changes their picture.

    Only call if avatar_url changed from previous poll.
    """
    now = utcnow_iso()
    conn.execute(
        "UPDATE avatar_history SET last_seen_at=? "
        "WHERE target_id=? AND url != ? AND last_seen_at IS NULL",
        (now, target_id, current_url),
    )


# In tracker._upsert_target, after profile is fetched:
# self._update_avatar_cache(conn, target_id, profile)
#
# Optionally, track avatar changes:
# prev_url = conn.execute(
#     "SELECT avatar_url FROM targets WHERE id=?", (target_id,)
# ).fetchone()
# if prev_url and prev_url["avatar_url"] != profile.avatar_url:
#     self._retire_old_avatars(conn, target_id, profile.avatar_url)
