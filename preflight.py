"""Preflight validation: check credentials before scheduler starts."""
from __future__ import annotations

import os
import socket
from pathlib import Path
from urllib.parse import urlparse

from db import connect

# Hard requirements — missing any of these is a startup failure.
REQUIRED = {
    "reddit": ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"],
}

# Optional — missing means degraded mode, not failure.
OPTIONAL = {
    "facebook": ["FB_COOKIES_FILE"],
}

# Snapchat scraper URL — configurable via env var
SNAPCHAT_URL = os.environ.get("SNAPCHAT_SCRAPER_URL", "http://localhost:8000")


def _check_snapchat() -> str | None:
    """Check if Snapchat scraper is listening (TCP connect).

    Returns:
        Error message if unreachable, None if OK.
    """
    parsed = urlparse(SNAPCHAT_URL)
    host = parsed.hostname or "localhost"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    try:
        with socket.create_connection((host, port), timeout=3):
            return None  # Connected, scraper is listening
    except OSError as e:
        return f"snapchat: scraper not reachable at {SNAPCHAT_URL} ({e})"


def preflight(db_path: Path, check_snapchat: bool = True) -> tuple[list[str], list[str]]:
    """Validate credentials and dependencies before scheduler starts.

    Args:
        db_path: path to osint.db
        check_snapchat: whether to check Snapchat scraper reachability

    Returns:
        (errors, warnings)
        - Empty errors: safe to start
        - Non-empty errors: startup failure (exit 1)
        - Warnings: degraded mode (print but continue)
    """
    conn = connect(db_path)
    try:
        platforms = {
            r["platform"]
            for r in conn.execute("SELECT DISTINCT platform FROM target_schedule")
        }
    finally:
        conn.close()

    errors: list[str] = []
    warnings: list[str] = []

    # Check required credentials per platform
    for p in sorted(platforms):
        for var in REQUIRED.get(p, []):
            if not os.environ.get(var):
                errors.append(f"{p}: {var} is not set")

        # Check optional credentials
        for var in OPTIONAL.get(p, []):
            if not os.environ.get(var):
                warnings.append(f"{p}: {var} not set — running in anonymous mode")

        # Facebook-specific: validate cookie file exists
        if p == "facebook":
            path = os.environ.get("FB_COOKIES_FILE")
            if path and not Path(path).exists():
                errors.append(f"facebook: FB_COOKIES_FILE points to missing file: {path}")

        # Snapchat-specific: check scraper is listening
        if p == "snapchat" and check_snapchat:
            err = _check_snapchat()
            if err:
                errors.append(err)

    return errors, warnings
