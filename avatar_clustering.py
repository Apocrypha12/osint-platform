"""Avatar clustering: identify same account across platforms via perceptual hash.

pHash (perceptual hash) survives resizing, compression, and filtering.
Accounts with similar avatars within Hamming distance threshold are clustered.
"""
from __future__ import annotations
import io
from pathlib import Path

import imagehash
import requests
from PIL import Image

from db import connect


def phash(data: bytes) -> str:
    """Perceptual hash of image data."""
    try:
        return str(imagehash.phash(Image.open(io.BytesIO(data))))
    except Exception:
        return None


def distance(hash_a: str, hash_b: str) -> int:
    """Hamming distance between two pHashes."""
    try:
        h_a = imagehash.hex_to_hash(hash_a)
        h_b = imagehash.hex_to_hash(hash_b)
        return h_a - h_b
    except Exception:
        return 1000


def download_avatar(url: str) -> bytes | None:
    """Download avatar image."""
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return r.content
    except Exception:
        return None


def compute_avatar_hashes(db_path: Path) -> dict[int, str]:
    """Compute pHashes for all target avatars.

    Returns: {target_id: phash_string}
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT id, avatar_url FROM targets WHERE avatar_url IS NOT NULL"
        ).fetchall()
    finally:
        conn.close()

    hashes = {}
    for row in rows:
        data = download_avatar(row["avatar_url"])
        if data:
            h = phash(data)
            if h:
                hashes[row["id"]] = h
    return hashes


def cluster_avatars(db_path: Path, threshold: int = 10) -> list[list[dict]]:
    """Group accounts whose avatars are within Hamming distance threshold.

    Uses union-find to cluster similar avatars.

    Args:
        db_path: path to osint.db
        threshold: max Hamming distance to consider similar (0-64)

    Returns:
        List of clusters, each containing {target_id, platform, username, phash}
    """
    hashes = compute_avatar_hashes(db_path)
    if not hashes:
        return []

    # Union-find
    parent = {tid: tid for tid in hashes}

    def find(x):
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py

    # Link similar avatars
    tids = list(hashes.keys())
    for i, a in enumerate(tids):
        for b in tids[i+1:]:
            if distance(hashes[a], hashes[b]) <= threshold:
                union(a, b)

    # Group by cluster
    clusters_dict = {}
    for tid in tids:
        root = find(tid)
        if root not in clusters_dict:
            clusters_dict[root] = []
        clusters_dict[root].append(tid)

    # Fetch target details for each cluster
    conn = connect(db_path)
    try:
        clusters_out = []
        for cluster_ids in clusters_dict.values():
            if len(cluster_ids) > 1:  # Only multi-member clusters
                cluster = []
                for tid in cluster_ids:
                    row = conn.execute(
                        "SELECT platform, user_id, username FROM targets WHERE id=?",
                        (tid,)
                    ).fetchone()
                    if row:
                        cluster.append({
                            "target_id": tid,
                            "platform": row["platform"],
                            "username": row["username"],
                            "phash": hashes[tid],
                        })
                if cluster:
                    clusters_out.append(cluster)
        return clusters_out
    finally:
        conn.close()
