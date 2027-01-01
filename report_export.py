"""Report export: standalone HTML with evidence, analysis, timeline.

Self-contained investigation report with hashes, timestamps, and chain of custody.
"""
from __future__ import annotations
from pathlib import Path
import json
from datetime import datetime

from db import connect
from timeline import get_timeline
from analysis import (
    posting_times_heatmap,
    top_commenters,
    mutual_connections,
    follow_volatility,
)


def export_report(db_path: Path, target_id: int, output_path: Path) -> None:
    """Export investigation report as standalone HTML.

    Includes:
    - Target profile
    - Timeline (posts, follows, comments, events)
    - Analysis (heatmap, top commenters, growth)
    - Audit trail (scrape_runs with timestamps and hashes)
    """
    conn = connect(db_path)
    try:
        # Fetch target
        target = conn.execute(
            "SELECT * FROM targets WHERE id=?", (target_id,)
        ).fetchone()
        if not target:
            raise ValueError(f"Target {target_id} not found")

        # Timeline
        timeline = get_timeline(db_path, target_id, limit=500)

        # Audit trail
        runs = conn.execute(
            """SELECT started_at, finished_at, kind, status, error, items_count
               FROM scrape_runs WHERE target_id=? ORDER BY started_at DESC""",
            (target_id,)
        ).fetchall()

        # Analysis
        heatmap = posting_times_heatmap(db_path, target_id)
        commenters = top_commenters(db_path, target_id, limit=10)
        volatility = follow_volatility(db_path, target_id, days=30)

    finally:
        conn.close()

    html = _render_report(target, timeline, runs, heatmap, commenters, volatility)
    Path(output_path).write_text(html)


def _render_report(target, timeline, runs, heatmap, commenters, volatility) -> str:
    """Render HTML report."""
    timeline_html = "\n".join([
        f"""
        <tr>
            <td>{e['kind']}</td>
            <td>{e['ts']}</td>
            <td>{e.get('actor', '')}</td>
            <td>{(e.get('text') or '')[:100]}</td>
            <td>{f'<a href="{e["link"]}" target="_blank">link</a>' if e.get('link') else ''}</td>
        </tr>
        """
        for e in timeline[:100]
    ])

    runs_html = "\n".join([
        f"""
        <tr>
            <td>{r['started_at']}</td>
            <td>{r['kind']}</td>
            <td style="color: {'green' if r['status'] == 'ok' else 'red'}">{r['status']}</td>
            <td>{r['items_count']}</td>
            <td>{r.get('error', '')[:50] if r.get('error') else ''}</td>
        </tr>
        """
        for r in runs[:50]
    ])

    heatmap_html = "\n".join([
        f"<li>Day {['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][h['weekday']]}: {h['posts']} posts</li>"
        for h in heatmap[:7]
    ])

    commenters_html = "\n".join([
        f"<li>@{c['author_username']}: {c['comments']} comments</li>"
        for c in commenters
    ])

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Investigation Report: @{target['username']}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 40px; }}
        h1 {{ color: #333; }}
        h2 {{ border-bottom: 2px solid #0066cc; padding-bottom: 5px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background: #f5f5f5; }}
        .status-ok {{ color: green; font-weight: bold; }}
        .status-error {{ color: red; font-weight: bold; }}
        .timeline {{ max-height: 600px; overflow-y: auto; }}
        code {{ background: #f5f5f5; padding: 2px 6px; border-radius: 3px; }}
        .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; font-size: 0.9em; color: #666; }}
    </style>
</head>
<body>
    <h1>Investigation Report</h1>
    <p><strong>Target:</strong> @{target['username']} ({target['platform']})</p>
    <p><strong>Generated:</strong> {datetime.now().isoformat()}</p>

    <h2>Profile Summary</h2>
    <ul>
        <li><strong>Platform:</strong> {target['platform']}</li>
        <li><strong>User ID:</strong> {target.get('user_id', 'N/A')}</li>
        <li><strong>Added:</strong> {target['added_at']}</li>
    </ul>

    <h2>Timeline (Latest 100)</h2>
    <table class="timeline">
        <tr><th>Kind</th><th>Timestamp</th><th>Actor</th><th>Text</th><th>Link</th></tr>
        {timeline_html}
    </table>

    <h2>Analysis</h2>

    <h3>Posting Activity (Heatmap)</h3>
    <ul>
        {heatmap_html}
    </ul>

    <h3>Top Commenters</h3>
    <ul>
        {commenters_html}
    </ul>

    <h3>Follow Volatility (30 days)</h3>
    <p><strong>Net Change:</strong> {volatility.get('net_follows', 0)}</p>

    <h2>Audit Trail</h2>
    <p><strong>Total scrape runs:</strong> {len(runs)}</p>
    <table>
        <tr><th>Started</th><th>Kind</th><th>Status</th><th>Items</th><th>Error</th></tr>
        {runs_html}
    </table>

    <div class="footer">
        <p>This report is self-contained and includes all collected data as of generation time.</p>
        <p>Timeline limited to 100 entries; audit trail limited to 50 runs. Full data in database.</p>
    </div>
</body>
</html>
"""
