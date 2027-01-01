"""Username check across Maigret's site database, run as its command-line tool."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from scripts import evidence

USERNAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")
TIMEOUT = 300
CANDIDATE = "handle is registered; nothing ties it to the target"


def find_handle(username: str, top_sites: int = 50, db=None) -> dict:
    if not USERNAME.fullmatch(username):
        raise ValueError("Use only letters, numbers, dots, dashes and underscores for the username")
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            [sys.executable, "-m", "maigret", username, "--top-sites", str(top_sites),
             "-J", "simple", "-fo", folder, "--no-color", "--no-progressbar"],
            capture_output=True, timeout=TIMEOUT, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        report = Path(folder) / f"report_{username}_simple.json"
        ran = report.exists()
        data = json.loads(report.read_text(encoding="utf-8")) if ran else {}
    found = sorted(
        (
            {"site": site, "url": status.get("url"), "confidence": "candidate", "note": CANDIDATE}
            for site, entry in data.items()
            for status in [entry.get("status") or {}]
            if status.get("status") == "Claimed"
        ),
        key=lambda f: f["site"],
    )
    result = {"found": found, "sites_checked": top_sites}
    if db is not None:
        seed = f"username:{username.lower()}"
        result["changes"] = [evidence.record(db, seed, "maigret", [
            {"a": seed, "relation": "claims handle on", "b": f"site:{f['site']}", "status": "possible",
             "source": f["url"]} for f in found], ok=ran)]
        result["graph"] = evidence.graph(db, seed)
    return result
