"""Evidence integrity: append-only hash-chained log.

Tamper with any record and the chain breaks. Each entry carries the previous
entry's hash, making it forensically sound for investigations.
"""
from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


class EvidenceLog:
    """Append-only, hash-chained log for chain-of-custody.

    Each entry includes:
    - ts: timestamp (ISO 8601)
    - kind: event type (scrape, download, analysis)
    - ref: reference (target_id, file_id, etc.)
    - sha256: hash of data (if applicable)
    - bytes: size of data
    - prev: hash of previous entry (chain link)
    - hash: hash of this entry (computed)

    Editing any record invalidates everything after it.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _last_hash(self) -> str:
        """Get the hash of the last entry, or 0x64 for empty log."""
        if not self.path.exists():
            return "0" * 64
        lines = self.path.read_text().strip().splitlines()
        if not lines:
            return "0" * 64
        return json.loads(lines[-1])["hash"]

    def record(self, kind: str, ref: str, data: bytes | None = None, **meta) -> dict:
        """Append an entry to the log.

        Args:
            kind: event type ('scrape', 'download', 'analysis', etc.)
            ref: reference identifier (target_id, file path, etc.)
            data: optional binary data to hash
            **meta: additional fields (target, platform, etc.)

        Returns:
            The recorded entry dict with hash and timestamp.
        """
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kind": kind,
            "ref": ref,
            "prev": self._last_hash(),
            **meta,
        }
        if data is not None:
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            entry["bytes"] = len(data)

        # Hash the entry (deterministic, sorted keys)
        entry["hash"] = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()
        ).hexdigest()

        # Append to log
        with self.path.open("a") as f:
            f.write(json.dumps(entry) + "\n")

        return entry

    def verify(self) -> bool:
        """Verify chain integrity.

        Returns True if all hashes are valid and chain is unbroken.
        Returns False if any record was tampered with.
        """
        if not self.path.exists():
            return True

        prev = "0" * 64
        for line in self.path.read_text().strip().splitlines():
            e = json.loads(line)

            # Check chain link
            if e["prev"] != prev:
                return False

            # Recompute hash
            body = {k: v for k, v in e.items() if k != "hash"}
            expected_hash = hashlib.sha256(
                json.dumps(body, sort_keys=True).encode()
            ).hexdigest()
            if expected_hash != e["hash"]:
                return False

            prev = e["hash"]

        return True

    def entries(self) -> list[dict]:
        """Read all entries from the log."""
        if not self.path.exists():
            return []
        return [
            json.loads(line)
            for line in self.path.read_text().strip().splitlines()
        ]
