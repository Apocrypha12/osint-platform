"""Investigation case management: grouping targets with notes."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from db import connect


def utcnow_iso() -> str:
    """Current UTC time as ISO 8601."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_case(db_path: Path, name: str, description: str | None = None) -> int:
    """Create a new investigation case.

    Returns: case_id
    """
    conn = connect(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO cases (name, description, created_at) VALUES (?, ?, ?)",
            (name, description or "", utcnow_iso()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def add_target_to_case(db_path: Path, case_id: int, target_id: int) -> None:
    """Add a target to a case."""
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO case_targets (case_id, target_id) VALUES (?, ?)",
            (case_id, target_id),
        )
        conn.commit()
    finally:
        conn.close()


def add_note(db_path: Path, case_id: int, text: str,
             target_id: int | None = None) -> int:
    """Add a note to a case (optionally linked to a target).

    Returns: note_id
    """
    conn = connect(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO case_notes (case_id, target_id, text, created_at) "
            "VALUES (?, ?, ?, ?)",
            (case_id, target_id, text, utcnow_iso()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def list_cases(db_path: Path) -> list[dict]:
    """List all cases with target counts."""
    conn = connect(db_path)
    try:
        rows = conn.execute(
            """SELECT c.*,
                      (SELECT COUNT(*) FROM case_targets ct
                       WHERE ct.case_id = c.id) AS targets
               FROM cases c
               ORDER BY c.created_at DESC"""
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_case_notes(db_path: Path, case_id: int, limit: int = 100) -> list[dict]:
    """Get notes for a case."""
    conn = connect(db_path)
    try:
        rows = conn.execute(
            """SELECT cn.*, t.platform, t.username
               FROM case_notes cn
               LEFT JOIN targets t ON t.id = cn.target_id
               WHERE cn.case_id = ?
               ORDER BY cn.created_at DESC
               LIMIT ?""",
            (case_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def case_timeline(db_path: Path, case_id: int, limit: int = 200) -> list[dict]:
    """Merged timeline of all events from all targets in a case.

    Combines follow_events and post_events, sorted by timestamp.
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            """SELECT t.platform, t.username, fe.event AS kind,
                      fe.detected_at AS ts, fe.username AS actor, NULL AS text, NULL AS link
               FROM follow_events fe
               JOIN targets t ON t.id = fe.target_id
               JOIN case_targets ct ON ct.target_id = t.id
               WHERE ct.case_id = ?

               UNION ALL

               SELECT t.platform, t.username, pe.event, pe.detected_at, NULL, NULL, pe.url
               FROM post_events pe
               JOIN targets t ON t.id = pe.target_id
               JOIN case_targets ct ON ct.target_id = t.id
               WHERE ct.case_id = ?

               ORDER BY ts DESC
               LIMIT ?""",
            (case_id, case_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_case(db_path: Path, case_id: int) -> None:
    """Delete a case (cascades to case_targets and case_notes)."""
    conn = connect(db_path)
    try:
        conn.execute("DELETE FROM cases WHERE id=?", (case_id,))
        conn.commit()
    finally:
        conn.close()
