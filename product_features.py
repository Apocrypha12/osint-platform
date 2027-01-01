"""Product features: case management, alert rules, person timeline, media dedup."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from db import connect
from timeline import get_timeline


class CaseManager:
    """Manage investigation cases (target groups + notes)."""

    def __init__(self, db_path: Path):
        self.db_path = db_path

    def create_case(self, name: str, description: str = "") -> int:
        """Create a new investigation case."""
        conn = connect(self.db_path)
        try:
            cursor = conn.execute(
                "INSERT INTO cases (name, description, created_at) "
                "VALUES (?, ?, datetime('now')) RETURNING id",
                (name, description),
            )
            case_id = cursor.fetchone()[0]
            conn.commit()
            return case_id
        finally:
            conn.close()

    def add_target(self, case_id: int, target_id: int) -> None:
        """Add a target to a case."""
        conn = connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR IGNORE INTO case_targets (case_id, target_id) "
                "VALUES (?, ?)",
                (case_id, target_id),
            )
            conn.commit()
        finally:
            conn.close()

    def add_note(self, case_id: int, text: str, target_id: int | None = None) -> int:
        """Add a note to a case (optionally linked to a target)."""
        conn = connect(self.db_path)
        try:
            cursor = conn.execute(
                "INSERT INTO case_notes (case_id, target_id, text, created_at) "
                "VALUES (?, ?, ?, datetime('now')) RETURNING id",
                (case_id, target_id, text),
            )
            note_id = cursor.fetchone()[0]
            conn.commit()
            return note_id
        finally:
            conn.close()

    def case_timeline(self, case_id: int, limit: int = 300) -> list[dict]:
        """Merged timeline of all targets in a case."""
        conn = connect(self.db_path)
        try:
            rows = conn.execute(
                """SELECT t.platform, t.username, fe.event, fe.detected_at,
                          fe.user_id, fe.username
                   FROM follow_events fe
                   JOIN targets t ON t.id = fe.target_id
                   JOIN case_targets ct ON ct.target_id = t.id
                   WHERE ct.case_id = ?
                   ORDER BY fe.detected_at DESC
                   LIMIT ?""",
                (case_id, limit),
            ).fetchall()
        finally:
            conn.close()

        return [dict(r) for r in rows]


class AlertRuleEngine:
    """Evaluate conditional alert rules."""

    def __init__(self, db_path: Path):
        self.db_path = db_path

    def check_rules(self, target_id: int, event: dict) -> list[dict]:
        """Check which alert rules fire for an event.

        Returns: list of rule dicts that matched
        """
        conn = connect(self.db_path)
        try:
            rules = conn.execute(
                "SELECT * FROM alert_rules WHERE target_id=? AND enabled=1",
                (target_id,),
            ).fetchall()
        finally:
            conn.close()

        fired = []
        for rule in rules:
            # Must match event type
            if rule["kind"] != event.get("kind"):
                continue

            # Type-specific threshold checks
            if rule["kind"] == "follower_drop":
                pct_drop = event.get("pct_drop", 0)
                threshold = rule["threshold"] or 0.05  # 5% default
                if pct_drop >= threshold:
                    fired.append(dict(rule))
            else:
                # Other event types fire if they match the kind
                fired.append(dict(rule))

        return fired


def person_timeline(db_path: Path, target_id: int, limit: int = 300) -> list[dict]:
    """Merged timeline of all linked accounts (same person).

    Uses identity_links to find cross-platform accounts, merges their timelines.
    """
    conn = connect(db_path)
    try:
        # Get the target's platform and user_id
        target = conn.execute(
            "SELECT platform, user_id FROM targets WHERE id=?", (target_id,)
        ).fetchone()

        if not target:
            return []

        # Find all linked accounts
        linked = conn.execute(
            """SELECT b_platform, b_user_id FROM identity_links
               WHERE a_platform = ? AND a_user_id = ?""",
            (target["platform"], target["user_id"]),
        ).fetchall()

        # Resolve linked accounts back to target_ids
        target_ids = [target_id]
        for link in linked:
            row = conn.execute(
                "SELECT id FROM targets WHERE platform=? AND user_id=?",
                (link["b_platform"], link["b_user_id"]),
            ).fetchone()
            if row:
                target_ids.append(row[0])
    finally:
        conn.close()

    # Fetch timeline for all linked targets
    all_events = []
    for tid in target_ids:
        all_events.extend(get_timeline(db_path, tid, limit=limit * 2))

    # Sort by timestamp, most recent first
    all_events.sort(key=lambda e: e.get("ts") or "", reverse=True)

    return all_events[:limit]


def find_duplicate_media(db_path: Path) -> list[dict]:
    """Find media files that appear on multiple targets (identical sha256).

    Returns: list of {"sha256": ..., "count": ..., "targets": [...]}
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            """SELECT m.sha256, COUNT(*) AS n,
                      GROUP_CONCAT(DISTINCT t.platform || ':' || t.username) AS targets
               FROM media m
               JOIN posts p ON p.id = m.post_id
               JOIN targets t ON t.id = p.target_id
               WHERE m.sha256 IS NOT NULL
               GROUP BY m.sha256
               HAVING n > 1
               ORDER BY n DESC"""
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "sha256": r["sha256"],
            "count": r["n"],
            "targets": (r["targets"] or "").split(","),
        }
        for r in rows
    ]
