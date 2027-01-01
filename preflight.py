"""Preflight validation: check credentials before scheduler starts."""
from __future__ import annotations

import os
from pathlib import Path

from db import connect

# Hard requirements — missing any of these is a startup failure.
REQUIRED = {}

# Optional — missing means degraded mode, not failure.
OPTIONAL = {
    "x": ["X_BEARER_TOKEN"],  # X/Twitter API v2 bearer token from developer.twitter.com
}


def preflight(db_path: Path) -> tuple[list[str], list[str]]:
    """Validate credentials and dependencies before scheduler starts.

    Args:
        db_path: path to osint.db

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
            for r in conn.execute(
                "SELECT DISTINCT t.platform FROM target_schedule s "
                "JOIN targets t ON t.id = s.target_id"
            )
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

    return errors, warnings
