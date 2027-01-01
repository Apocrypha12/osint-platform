"""Weekly digest of bypass health and recoveries, emailed if SMTP is configured."""
import html
import os
import smtplib
import sys
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adapters import bypass_log  # noqa: E402
from db import connect  # noqa: E402

DB = Path(os.environ.get("OSINT_DB", ROOT / "osint.db"))
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASS = os.environ.get("SMTP_PASS")
DIGEST_TO = os.environ.get("DIGEST_TO", SMTP_USER)


def build_html(conn) -> str:
    today = datetime.now(timezone.utc).date()
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    health = bypass_log.strategy_health(conn)
    state = {s["strategy"]: s for s in bypass_log.strategy_state(conn)}
    restricted = [r["username"] for r in conn.execute(
        "SELECT username FROM targets WHERE status = 'restricted' ORDER BY username").fetchall()]
    recovered = conn.execute(
        """SELECT username, strategy, created_at FROM bypass_attempts
           WHERE ok = 1 AND created_at >= ? ORDER BY created_at DESC""",
        (cutoff,),
    ).fetchall()

    rows = "".join(
        f"<tr><td>{html.escape(h['strategy'])}</td><td>{h['wins']}/{h['attempts']}</td>"
        f"<td>{h['pct']}%</td>"
        f"<td>{'disabled' if state.get(h['strategy'], {}).get('enabled') == 0 else 'active'}</td></tr>"
        for h in health
    )
    recoveries = "".join(
        f"<li>@{html.escape(r['username'])} recovered via <b>{html.escape(r['strategy'])}</b> "
        f"at {html.escape(r['created_at'])}</li>"
        for r in recovered
    ) or "<li>No recoveries this week.</li>"
    still = ", ".join("@" + html.escape(u) for u in restricted) or "none"
    alerts = bypass_log.week_over_week(conn)
    alert_html = ""
    if alerts:
        items = "".join(
            f"<li><b>{html.escape(a['strategy'])}</b>: {a['last_week']}% → {a['this_week']}% (−{a['drop']} pts)</li>"
            for a in alerts
        )
        alert_html = f"<h3 style='color:#b91c1c'>Strategy degradation</h3><ul>{items}</ul>"

    return f"""
    <html><body style="font-family:sans-serif">
      <h2>Weekly OSINT digest, {today}</h2>
      {alert_html}
      <h3>Bypass strategy health</h3>
      <table border="1" cellpadding="4" cellspacing="0">
        <tr><th>Strategy</th><th>Wins</th><th>Success</th><th>State</th></tr>
        {rows}
      </table>
      <h3>Recovered this week</h3>
      <ul>{recoveries}</ul>
      <h3>Still restricted</h3>
      <p>{len(restricted)} target(s): {still}</p>
    </body></html>
    """


def send(body: str) -> bool:
    if not (SMTP_USER and SMTP_PASS and DIGEST_TO):
        print("[digest] SMTP not configured, skipping send", flush=True)
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"OSINT weekly digest, {datetime.now(timezone.utc).date()}"
    msg["From"] = SMTP_USER
    msg["To"] = DIGEST_TO
    msg.attach(MIMEText(body, "html"))
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
    print(f"[digest] sent to {DIGEST_TO}", flush=True)
    return True


def run() -> bool:
    conn = connect(DB)
    try:
        body = build_html(conn)
    finally:
        conn.close()
    return send(body)


if __name__ == "__main__":
    run()
