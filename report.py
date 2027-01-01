"""Generate standalone HTML investigation reports."""
from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path

from db import connect
from timeline import get_timeline
from evidence import EvidenceLog
from cases import case_timeline


def _esc(v) -> str:
    """Escape value or return em-dash."""
    return html.escape(str(v)) if v is not None else "—"


def _table(rows, cols: list[str]) -> str:
    """Generate HTML table from list of dicts."""
    if not rows:
        return "<p><i>none</i></p>"

    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = "".join(
        "<tr>" + "".join(f"<td>{_esc(r.get(c))}</td>" for c in cols) + "</tr>"
        for r in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def build_report(db_path: Path, target_id: int, out_path: Path,
                 evidence_log_path: Path | None = None) -> Path:
    """Generate standalone HTML report for target.

    Args:
        db_path: path to osint.db
        target_id: target ID to report on
        out_path: where to write HTML file
        evidence_log_path: optional path to evidence.jsonl (for chain validation)

    Returns: path to written HTML file
    """
    conn = connect(db_path)
    try:
        target = conn.execute(
            "SELECT * FROM targets WHERE id=?", (target_id,)
        ).fetchone()
        if target is None:
            raise ValueError(f"no target {target_id}")

        # Follower events (200 most recent)
        follow_events = conn.execute(
            "SELECT event, detected_at, username FROM follow_events "
            "WHERE target_id=? ORDER BY detected_at DESC LIMIT 200",
            (target_id,),
        ).fetchall()

        # Profile changes (100 most recent)
        profile_events = conn.execute(
            "SELECT field, old_value, new_value, detected_at FROM profile_events "
            "WHERE target_id=? ORDER BY detected_at DESC LIMIT 100",
            (target_id,),
        ).fetchall()

        # Post events (200 most recent)
        post_events = conn.execute(
            "SELECT event, detected_at, post_id, url FROM post_events "
            "WHERE target_id=? ORDER BY detected_at DESC LIMIT 200",
            (target_id,),
        ).fetchall()

        # Media manifest
        media = conn.execute(
            "SELECT kind, source_id, sha256, bytes, downloaded_at FROM media "
            "WHERE owner_target_id=? ORDER BY downloaded_at DESC LIMIT 200",
            (target_id,),
        ).fetchall()

        # Identity links (both directions)
        links = conn.execute(
            """SELECT a_platform, a_user_id, b_platform, b_user_id, confidence
               FROM identity_links
               WHERE (a_platform=? AND a_user_id=?) OR (b_platform=? AND b_user_id=?)""",
            (target["platform"], target["user_id"],
             target["platform"], target["user_id"]),
        ).fetchall()
    finally:
        conn.close()

    # Timeline (300 events)
    timeline = get_timeline(db_path, target_id, limit=300)

    # Evidence chain status
    chain_ok = None
    if evidence_log_path is None:
        evidence_log_path = Path("evidence.jsonl")
    if evidence_log_path.exists():
        chain_ok = EvidenceLog(evidence_log_path).verify()

    # Build HTML
    parts = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        "<title>OSINT report</title>",
        "<style>",
        "body{font-family:system-ui,sans-serif;max-width:1000px;margin:2rem auto;"
        "padding:0 1rem;line-height:1.5;color:#333}",
        "h1{color:#1e40af;border-bottom:2px solid #3b82f6;padding-bottom:0.5rem}",
        "h2{color:#1e40af;margin-top:2rem;border-bottom:1px solid #ddd;font-size:1.2rem}",
        "table{border-collapse:collapse;width:100%;font-size:13px;margin:1rem 0}",
        "th,td{border:1px solid #ccc;padding:6px 8px;text-align:left}",
        "th{background:#f0f0f0;font-weight:bold}",
        "td{word-break:break-word}",
        "p{margin:0.5rem 0}",
        ".meta{color:#666;font-size:12px}",
        ".valid{color:#059669;font-weight:bold}",
        ".broken{color:#dc2626;font-weight:bold}",
        ".neutral{color:#666}",
        "hr{margin:2rem 0;border:none;border-top:1px solid #ddd}",
        "</style>",
        "</head><body>",

        # Header
        f"<h1>{_esc(target['platform']).upper()}: @{_esc(target['username'])}</h1>",
        f"<p><b>Display name:</b> {_esc(target.get('display_name'))}</p>",
        f"<p><b>User ID:</b> {_esc(target.get('user_id'))}</p>",
        "<p class='meta'><b>Evidence chain:</b> ",
    ]

    if chain_ok is True:
        parts.append("<span class='valid'>✓ VALID</span>")
    elif chain_ok is False:
        parts.append("<span class='broken'>✗ BROKEN</span>")
    else:
        parts.append("<span class='neutral'>— no log</span>")

    parts.extend([
        f"</p><p class='meta'><b>Generated:</b> "
        f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}</p>",
        "<hr>",

        # Sections
        "<h2>Profile changes</h2>",
        _table([dict(r) for r in profile_events],
               ["field", "old_value", "new_value", "detected_at"]),

        "<h2>Follower events</h2>",
        _table([dict(r) for r in follow_events],
               ["event", "username", "detected_at"]),

        "<h2>Post events</h2>",
        _table([dict(r) for r in post_events],
               ["event", "post_id", "url", "detected_at"]),

        "<h2>Identity links</h2>",
        _table([dict(r) for r in links],
               ["a_platform", "a_user_id", "b_platform", "b_user_id", "confidence"]),

        "<h2>Media manifest</h2>",
        _table([dict(r) for r in media],
               ["kind", "source_id", "sha256", "bytes", "downloaded_at"]),

        "<h2>Timeline (300 recent events)</h2>",
        _table([dict(r) for r in timeline],
               ["kind", "ts", "actor", "text", "link"]),

        "<hr>",
        "<p class='meta'>This is a standalone report. Open in any browser. No dependencies.</p>",
        "</body></html>",
    ])

    # Write file
    content = "\n".join(parts)
    out_path.write_text(content, encoding="utf-8")
    return out_path


def export_report(db_path: Path, target_id: int,
                  output_dir: Path | None = None,
                  evidence_log_path: Path | None = None) -> Path:
    """Export report to file (platform_username.html)."""
    conn = connect(db_path)
    try:
        target = conn.execute(
            "SELECT platform, username FROM targets WHERE id=?", (target_id,)
        ).fetchone()
    finally:
        conn.close()

    if target is None:
        raise ValueError(f"target {target_id} not found")

    output_dir = output_dir or Path("reports")
    output_dir.mkdir(exist_ok=True)

    filename = f"{target['platform']}_{target['username']}.html"
    output_path = output_dir / filename

    return build_report(db_path, target_id, output_path, evidence_log_path)


def build_case_report(db_path: Path, case_id: int, out_path: Path,
                      evidence_log_path: Path | None = None) -> Path:
    """Generate standalone HTML report for a case.

    Includes:
    - Case info (name, description)
    - All targets in case
    - All notes
    - Merged timeline (all events from all targets)
    """
    conn = connect(db_path)
    try:
        case = conn.execute(
            "SELECT * FROM cases WHERE id=?", (case_id,)
        ).fetchone()
        if case is None:
            raise ValueError(f"no case {case_id}")

        # All targets in case
        targets = conn.execute(
            """SELECT t.* FROM targets t
               JOIN case_targets ct ON ct.target_id = t.id
               WHERE ct.case_id = ?""",
            (case_id,),
        ).fetchall()

        # All notes in case
        notes = conn.execute(
            """SELECT n.text, n.created_at, t.platform, t.username
               FROM case_notes n
               LEFT JOIN targets t ON t.id = n.target_id
               WHERE n.case_id = ?
               ORDER BY n.created_at DESC""",
            (case_id,),
        ).fetchall()
    finally:
        conn.close()

    # Merged timeline
    timeline = case_timeline(db_path, case_id, limit=300)

    # Evidence chain
    if evidence_log_path is None:
        evidence_log_path = Path("evidence.jsonl")
    chain_ok = None
    if evidence_log_path.exists():
        chain_ok = EvidenceLog(evidence_log_path).verify()

    # Build HTML
    parts = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        "<title>OSINT case report</title>",
        "<style>",
        "body{font-family:system-ui,sans-serif;max-width:1000px;margin:2rem auto;"
        "padding:0 1rem;line-height:1.5;color:#333}",
        "h1{color:#1e40af;border-bottom:2px solid #3b82f6;padding-bottom:0.5rem}",
        "h2{color:#1e40af;margin-top:2rem;border-bottom:1px solid #ddd;font-size:1.2rem}",
        "table{border-collapse:collapse;width:100%;font-size:13px;margin:1rem 0}",
        "th,td{border:1px solid #ccc;padding:6px 8px;text-align:left}",
        "th{background:#f0f0f0;font-weight:bold}",
        "td{word-break:break-word}",
        "p{margin:0.5rem 0}",
        ".meta{color:#666;font-size:12px}",
        ".valid{color:#059669;font-weight:bold}",
        ".broken{color:#dc2626;font-weight:bold}",
        ".neutral{color:#666}",
        "hr{margin:2rem 0;border:none;border-top:1px solid #ddd}",
        "</style>",
        "</head><body>",

        # Header
        f"<h1>Case: {_esc(case['name'])}</h1>",
        f"<p>{_esc(case.get('description') or '')}</p>",
        "<p class='meta'><b>Evidence chain:</b> ",
    ]

    if chain_ok is True:
        parts.append("<span class='valid'>✓ VALID</span>")
    elif chain_ok is False:
        parts.append("<span class='broken'>✗ BROKEN</span>")
    else:
        parts.append("<span class='neutral'>— no log</span>")

    parts.extend([
        f"</p><p class='meta'><b>Generated:</b> "
        f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}</p>",
        "<hr>",

        # Sections
        "<h2>Targets ({} total)</h2>".format(len(targets)),
        _table([dict(r) for r in targets],
               ["platform", "username", "display_name", "user_id"]),

        "<h2>Notes ({} total)</h2>".format(len(notes)),
        _table([dict(r) for r in notes],
               ["created_at", "platform", "username", "text"]),

        "<h2>Case timeline (all events)</h2>",
        _table([dict(r) for r in timeline],
               ["platform", "username", "kind", "ts", "actor"]),

        "<hr>",
        "<p class='meta'>This is a standalone case report. Open in any browser. No dependencies.</p>",
        "</body></html>",
    ])

    # Write file
    content = "\n".join(parts)
    out_path.write_text(content, encoding="utf-8")
    return out_path


def export_case_report(db_path: Path, case_id: int,
                       output_dir: Path | None = None,
                       evidence_log_path: Path | None = None) -> Path:
    """Export case report to file (case_<id>.html)."""
    output_dir = output_dir or Path("reports")
    output_dir.mkdir(exist_ok=True)

    filename = f"case_{case_id}.html"
    output_path = output_dir / filename

    return build_case_report(db_path, case_id, output_path, evidence_log_path)
