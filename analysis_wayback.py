"""Wayback Machine lookups — find archived versions of URLs."""
from __future__ import annotations

import httpx


def wayback_snapshots(url: str, limit: int = 20) -> list[dict]:
    """Query Wayback Machine CDX for archived snapshots of URL.

    Returns list of snapshots in reverse chronological order.
    Each snapshot: {"timestamp": "YYYYMMDDhhmmss", "url": "...", "status": "200", ...}

    Use for: deleted posts, old bios, changed profile pictures, removed links.
    """
    try:
        r = httpx.get(
            "http://web.archive.org/cdx/search/cdx",
            params={
                "url": url,
                "output": "json",
                "limit": limit,
                "filter": "statuscode:200",
                "sort": "timestamp:desc",  # newest first
            },
            timeout=30,
        )
        r.raise_for_status()
    except httpx.HTTPError as e:
        return []

    data = r.json()
    if not data or len(data) < 2:
        return []

    header, *rows = data
    return [dict(zip(header, row)) for row in rows]


def wayback_playback_url(url: str, timestamp: str) -> str:
    """Build Wayback Machine playback URL for specific timestamp.

    Args:
        url: Original URL
        timestamp: Wayback timestamp (YYYYMMDDhhmmss format)

    Returns: https://web.archive.org/web/TIMESTAMP/URL
    """
    return f"https://web.archive.org/web/{timestamp}/{url}"


def find_deleted_content(db_path, url: str) -> list[dict]:
    """Find snapshots of a URL that no longer exists.

    Returns list of archived versions with timestamp and playback URL.
    """
    snapshots = wayback_snapshots(url)
    if not snapshots:
        return []

    return [
        {
            "timestamp": s["timestamp"],
            "captured": s["timestamp"][:4] + "-" + s["timestamp"][4:6] + "-" + s["timestamp"][6:8],
            "playback": wayback_playback_url(url, s["timestamp"]),
            "original": url,
        }
        for s in snapshots
    ]
