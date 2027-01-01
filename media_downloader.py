from __future__ import annotations
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Iterator
from urllib.parse import urlparse
from urllib.request import urlopen

from adapter import PlatformAdapter, Capability
from db import connect, utcnow_iso


class MediaDownloader:
    """Download + verify media from social profiles. Stores checksums to avoid re-dl."""

    def __init__(self, db_path: Path, media_dir: Path):
        self.db_path = db_path
        self.media_dir = Path(media_dir)
        self.media_dir.mkdir(parents=True, exist_ok=True)

    def _sha256_file(self, path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def _sha256_bytes(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def _local_path(self, platform: str, source_id: str, url: str) -> Path:
        """Derive a stable local path from platform, source_id, and URL."""
        ext = Path(urlparse(url).path).suffix or ".bin"
        safe_id = source_id.replace("/", "_").replace("\\", "_")[:50]
        return self.media_dir / platform / source_id[:2] / f"{safe_id}{ext}"

    def download(
        self,
        platform: str,
        owner_target_id: int | None,
        source_id: str,
        kind: str,
        url: str,
        force: bool = False,
    ) -> dict:
        """
        Download media from URL.
        kind: 'post' | 'story' | 'highlight' | 'comment' | 'profile_pic'
        Returns: {path, sha256, bytes, cached}
        """
        conn = connect(self.db_path)

        # Check if already downloaded and cached.
        if not force:
            row = conn.execute(
                "SELECT path, sha256, bytes FROM media WHERE platform=? AND source_id=? AND url=?",
                (platform, source_id, url),
            ).fetchone()
            if row:
                path = Path(row["path"])
                if path.exists():
                    return {
                        "path": str(path),
                        "sha256": row["sha256"],
                        "bytes": row["bytes"],
                        "cached": True,
                    }

        # Fetch + write
        local_path = self._local_path(platform, source_id, url)
        local_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with urlopen(url, timeout=30) as resp:
                data = resp.read()
            sha = self._sha256_bytes(data)
            with open(local_path, "wb") as f:
                f.write(data)

            # Record in DB.
            conn.execute(
                """INSERT OR REPLACE INTO media
                   (platform, owner_target_id, source_id, kind, url, path, sha256, bytes, downloaded_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    platform,
                    owner_target_id,
                    source_id,
                    kind,
                    url,
                    str(local_path),
                    sha,
                    len(data),
                    utcnow_iso(),
                ),
            )
            conn.close()

            return {"path": str(local_path), "sha256": sha, "bytes": len(data), "cached": False}

        except Exception as e:
            conn.close()
            raise RuntimeError(f"Failed to download {url}: {e}")

    def download_many(
        self, platform: str, owner_target_id: int, urls: list[str], kind: str
    ) -> list[dict]:
        """Download a batch of URLs for a target."""
        results = []
        for i, url in enumerate(urls):
            try:
                source_id = f"{owner_target_id}_{kind}_{i}"
                result = self.download(platform, owner_target_id, source_id, kind, url)
                results.append(result)
            except Exception as e:
                print(f"  [WARN] {url}: {e}")
                results.append({"url": url, "error": str(e)})
        return results
