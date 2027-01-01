"""Case functions the app calls through the Python worker. Each takes the app's connection."""
from pathlib import Path

from db import utcnow_iso
from report import export_case_zip


def _db_path(db) -> Path:
    return Path(db.execute("PRAGMA database_list").fetchone()[2])


def list_cases(db):
    rows = db.execute(
        """SELECT c.id, c.name, c.description, c.created_at,
                  (SELECT COUNT(*) FROM case_targets ct WHERE ct.case_id = c.id) AS target_count
           FROM cases c ORDER BY c.created_at DESC"""
    ).fetchall()
    return [dict(r) for r in rows]


def create_case(db, name: str, description: str = ""):
    name = (name or "").strip()
    if not name:
        raise ValueError("Give the case a name.")
    if db.execute("SELECT 1 FROM cases WHERE name = ?", (name,)).fetchone():
        raise ValueError(f'A case named "{name}" already exists.')
    cur = db.execute(
        "INSERT INTO cases (name, description, created_at) VALUES (?, ?, ?)",
        (name, (description or "").strip(), utcnow_iso()),
    )
    db.commit()
    return {"id": cur.lastrowid}


def case_detail(db, case_id: int):
    case = db.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    if case is None:
        raise ValueError("This case no longer exists.")
    targets = db.execute(
        """SELECT t.id, t.platform, t.username, t.status FROM targets t
           JOIN case_targets ct ON ct.target_id = t.id
           WHERE ct.case_id = ? ORDER BY t.username""",
        (case_id,),
    ).fetchall()
    return {"case": dict(case), "targets": [dict(t) for t in targets]}


def all_targets(db):
    rows = db.execute("SELECT id, platform, username FROM targets ORDER BY username").fetchall()
    return [dict(r) for r in rows]


def add_target(db, case_id: int, target_id: int):
    db.execute(
        "INSERT OR IGNORE INTO case_targets (case_id, target_id) VALUES (?, ?)", (case_id, target_id)
    )
    db.commit()
    return {"ok": True}


def remove_target(db, case_id: int, target_id: int):
    db.execute("DELETE FROM case_targets WHERE case_id = ? AND target_id = ?", (case_id, target_id))
    db.commit()
    return {"ok": True}


def export_zip(db, case_id: int) -> str:
    db_path = _db_path(db)
    return str(export_case_zip(db_path, case_id, db_path.parent / "reports"))
