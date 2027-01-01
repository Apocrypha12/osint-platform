"""Username check across Maigret's site database, run as its command-line tool, then checked against each page."""
import html
import json
import re
import secrets
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from scripts import evidence

USERNAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")
TIMEOUT = 300
PAGE_TIMEOUT = 10
VERIFY_WORKERS = 10
NOTE = {
    "likely": "the page shows this handle and the person's display name",
    "candidate": "the site has a page for this handle; nothing else ties it to the target",
}


def find_handle(username: str, top_sites: int = 50, display_name: str = "", db=None) -> dict:
    if not USERNAME.fullmatch(username):
        raise ValueError("Use only letters, numbers, dots, dashes and underscores for the username")
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            [sys.executable, "-m", "maigret", username, "--top-sites", str(top_sites),
             "-J", "simple", "-fo", folder, "--no-color", "--no-progressbar"],
            # The app worker is waiting on its own stdin; a program that inherits it freezes on Windows.
            stdin=subprocess.DEVNULL, capture_output=True, timeout=TIMEOUT, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        report = Path(folder) / f"report_{username}_simple.json"
        if not report.exists():
            raise ValueError("Maigret did not finish the check. Try again in a minute.")
        data = json.loads(report.read_text(encoding="utf-8"))
    claimed = [
        {"site": site, "url": status.get("url")}
        for site, entry in data.items()
        for status in [entry.get("status") or {}]
        if status.get("status") == "Claimed" and status.get("url")
    ]
    with ThreadPoolExecutor(max_workers=VERIFY_WORKERS) as pool:
        tiers = list(pool.map(lambda hit: _tier(hit["url"], username, display_name), claimed))
    found = sorted(
        (
            {"site": hit["site"], "url": hit["url"], "confidence": tier, "note": NOTE[tier]}
            for hit, tier in zip(claimed, tiers) if tier
        ),
        key=lambda f: (f["confidence"] != "likely", f["site"]),
    )
    result = {"found": found, "sites_checked": top_sites, "unverified": sum(1 for t in tiers if not t)}
    if db is not None:
        seed = f"username:{username.lower()}"
        result["changes"] = [evidence.record(db, seed, "maigret", [
            {"a": seed, "relation": "claims handle on", "b": f"site:{f['site']}",
             "status": "likely" if f["confidence"] == "likely" else "possible", "source": f["url"]}
            for f in found], ok=True)]
        result["graph"] = evidence.graph(db, seed)
    return result


def _tier(url: str, username: str, display_name: str):
    text = _page(url)
    if text is None or username.lower() not in text:
        return None
    if shows_person(text, display_name, username):
        return "likely"
    # Some sites repeat any name from the address, so a page for a made-up name must not look the same.
    made_up = f"zq{secrets.token_hex(6)}"
    start = url.lower().rfind(username.lower())
    if start < 0 or made_up in (_page(url[:start] + made_up + url[start + len(username):]) or ""):
        return None
    return "candidate"


def shows_person(text: str, display_name: str, username: str) -> bool:
    """Whether a page names the person. One word, or the username again, would match too many strangers."""
    words = re.findall(r"[^\W\d_]+", display_name.lower())[:2]
    if len(words) < 2 or "".join(words) in re.sub(r"[\W_]", "", username.lower()):
        return False
    return " ".join(words) in " ".join(html.unescape(text).split())


def _page(url: str):
    """The page as lower-case text, or None when it does not load."""
    try:
        response = httpx.get(url, timeout=PAGE_TIMEOUT, follow_redirects=True)
    except httpx.HTTPError:
        return None
    return response.text.lower() if response.status_code == 200 else None
