"""Re-check restricted Instagram targets and report which ones a bypass now reaches."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adapters.bypass_log import prune_dead_strategies, snapshot_health  # noqa: E402
from adapters.instagram import InstagramAdapter  # noqa: E402
from db import connect, init_db  # noqa: E402
from registry import get_adapter  # noqa: E402
from tracker import FollowerTracker  # noqa: E402

DB = Path(os.environ.get("OSINT_DB", ROOT / "osint.db"))


def _adapter():
    return get_adapter("instagram", ROOT / "sessions", {})


def _probe(adapter, username: str) -> bool:
    FollowerTracker(DB, adapter, "instagram", username, save_media=False).poll_profile()
    return True


def run_one(db, target_id: int) -> dict:
    """Re-probe one target from the app. `db` is the app's connection, injected by the worker."""
    row = db.execute("SELECT username, platform, provider_override FROM targets WHERE id = ?", (target_id,)).fetchone()
    if row is None or row["platform"] != "instagram":
        raise ValueError("This target is not an Instagram target.")
    try:
        _probe(_adapter(), row["username"])
        return {"ok": True}
    except RuntimeError as exc:
        return {"ok": False, "message": str(exc), "pinned": bool(row["provider_override"])}


class _SignedInResult:
    """A profile the app already read with its Instagram login, saved like any other check."""

    def __init__(self, username: str, user: dict):
        self.username, self.user = username, user

    def fetch_profile_status(self, username, session=None, disabled=None):
        profile = InstagramAdapter._profile_from_web_json(InstagramAdapter, self.user, self.username)
        return {"status": "ok", "user": profile, "attempts": [{"ok": True, "strategy": "signed_in"}]}


def save_signed_in(db, target_id: int, user: dict) -> dict:
    username = db.execute("SELECT username FROM targets WHERE id = ?", (target_id,)).fetchone()["username"]
    _probe(_SignedInResult(username, user), username)
    return {"ok": True}


def run() -> int:
    init_db(DB)
    conn = connect(DB)
    usernames = [
        row["username"]
        for row in conn.execute(
            "SELECT username FROM targets WHERE platform='instagram' AND status='restricted' AND provider_override IS NULL ORDER BY id"
        ).fetchall()
    ]
    conn.close()

    adapter = _adapter()
    recovered = 0
    for username in usernames:
        try:
            _probe(adapter, username)
            recovered += 1
            print(f"{username}: recovered", flush=True)
        except RuntimeError as exc:
            print(f"{username}: {exc}", flush=True)
        except Exception as exc:
            print(f"{username}: error, {exc}", flush=True)

    print(f"{recovered}/{len(usernames)} restricted target(s) recovered", flush=True)

    conn = connect(DB)
    pruned = prune_dead_strategies(conn)
    snapshot_health(conn)
    conn.close()
    print(f"disabled strategies: {', '.join(pruned) or 'none'}", flush=True)
    return recovered


if __name__ == "__main__":
    run()
