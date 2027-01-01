"""Accounts with a target's username on other sites: saves both searches and reads them back as one list."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from scripts import evidence
from scripts.username_dossier import _page, shows_person


def save_list(username: str, found: list, complete: bool, display_name: str = "", db=None) -> None:
    """Save the quick search's finds, looking on each page for the person's name."""
    def status(hit):
        return "likely" if shows_person(_page(hit["url"]) or "", display_name, username) else "possible"

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(status, found)) if display_name else ["possible"] * len(found)
    seed = f"username:{username.lower()}"
    evidence.record(db, seed, "sherlock", [
        {"a": seed, "relation": "claims handle on", "b": f"site:{hit['site']}", "status": state, "source": hit["url"]}
        for hit, state in zip(found, statuses)], ok=complete)


def saved(username: str, db=None) -> dict:
    seed = f"username:{username.lower()}"
    runs = {}
    for run in db.execute("SELECT id, provider, ran_at FROM evidence_runs WHERE seed = ? AND ok = 1 ORDER BY id", [seed]):
        runs.setdefault(run["provider"], []).append(run)
    accounts = {}
    for link in evidence.graph(db, seed):
        latest = runs[link["provider"]][-1]["id"]
        address = urlsplit(link["source"])
        key = (address.netloc.lower().removeprefix("www."), address.path.lower().rstrip("/"), address.query)
        account = accounts.setdefault(key, {
            "site": link["b"].split(":", 1)[1], "url": link["source"], "likely": False, "seen": False, "new": True})
        account["likely"] |= link["status"] == "likely"
        account["seen"] |= link["last_run"] == latest
        account["new"] &= len(runs[link["provider"]]) > 1 and link["first_run"] == latest
    return {
        "accounts": sorted(accounts.values(), key=lambda a: (not a["likely"], not a["seen"], a["site"].lower())),
        "checked_at": max((r[-1]["ran_at"] for r in runs.values()), default=None),
    }
