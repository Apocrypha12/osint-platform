"""Avatar pHash clustering — detect same person across accounts via profile pictures."""
from __future__ import annotations

import io
from pathlib import Path
from urllib.parse import quote

import httpx
from PIL import Image
import imagehash

from db import connect

AVATAR_DIR = Path("avatars")


def _phash(url: str) -> str | None:
    """Download image and compute perceptual hash."""
    try:
        r = httpx.get(url, timeout=20, follow_redirects=True)
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.content))
        return str(imagehash.phash(img))
    except Exception:
        return None


def cluster_avatars(db_path, threshold: int = 10) -> list[list[dict]]:
    """Cluster targets by avatar similarity (pHash).

    Same face across accounts = hard identity link.
    Hamming distance <= threshold = cluster together.

    Caching: pHashes cached in targets table with source URL.
    Cache auto-invalidates when avatar_url changes.

    Returns: list of clusters, each cluster is list of targets with similar avatars.
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT id, platform, username, avatar_url, "
            "       avatar_phash, avatar_phash_url "
            "FROM targets WHERE avatar_url IS NOT NULL"
        ).fetchall()

        # Compute or retrieve hashes
        hashed = []
        for r in rows:
            # Check cache: if hash exists AND source URL matches, use cached
            cached = (r["avatar_phash"] and r["avatar_phash_url"] == r["avatar_url"])

            if cached:
                h = r["avatar_phash"]
            else:
                # Download and compute hash (or update cache if URL changed)
                h = _phash(r["avatar_url"])
                if h:
                    conn.execute(
                        "UPDATE targets SET avatar_phash=?, avatar_phash_url=? WHERE id=?",
                        (h, r["avatar_url"], r["id"]),
                    )

            if h:
                hashed.append({**dict(r), "phash": h})
    finally:
        conn.close()

    if not hashed:
        return []

    # Union-find clustering
    parent = list(range(len(hashed)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Group by Hamming distance
    for i in range(len(hashed)):
        for j in range(i + 1, len(hashed)):
            dist = imagehash.hex_to_hash(hashed[i]["phash"]) - imagehash.hex_to_hash(
                hashed[j]["phash"]
            )
            if dist <= threshold:
                parent[find(i)] = find(j)

    # Collect clusters
    clusters: dict[int, list[dict]] = {}
    for i, h in enumerate(hashed):
        clusters.setdefault(find(i), []).append(h)

    # Return only multi-target clusters (same person)
    return [c for c in clusters.values() if len(c) > 1]


def download_avatar(url: str, target_id: int, phash: str) -> Path | None:
    """Download avatar and cache locally by target_id + phash.

    Preserves avatar even after account changes/deletes it.
    Returns local path if successful, None on failure.
    """
    AVATAR_DIR.mkdir(exist_ok=True)
    dest = AVATAR_DIR / f"{target_id}_{phash}.jpg"

    if dest.exists():
        return dest

    try:
        r = httpx.get(url, timeout=20, follow_redirects=True)
        r.raise_for_status()
        dest.write_bytes(r.content)
        return dest
    except Exception:
        return None


def reverse_search_urls(image_url: str) -> dict[str, str]:
    """Generate reverse image search URLs for external engines.

    No API keys needed — just open URLs and read results manually.
    """
    q = quote(image_url, safe="")
    return {
        "yandex": f"https://yandex.com/images/search?rpt=imageview&url={q}",
        "google": f"https://lens.google.com/uploadbyurl?url={q}",
        "tineye": f"https://tineye.com/search?url={q}",
    }
