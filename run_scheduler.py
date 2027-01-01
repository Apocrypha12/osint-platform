"""Scheduler entry point: adapter factory, CLI, and SaaS fallback."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from db import init_db, connect
from scheduler import SerialScheduler
from registry import get_adapter
from scrapling_client import ScraplingClient
from preflight import preflight


def adapter_factory(platform: str, client: ScraplingClient) -> object:
    """Create adapter with platform-specific config."""
    cfg = {"client": client}

    # Facebook: pass cookie file from environment
    if platform == "facebook":
        cfg["cookies_file"] = os.environ.get("FB_COOKIES_FILE")

    # Reddit: pass PRAW credentials from environment
    elif platform == "reddit":
        cfg.update(
            client_id=os.environ.get("REDDIT_CLIENT_ID"),
            client_secret=os.environ.get("REDDIT_CLIENT_SECRET"),
            user_agent=os.environ.get(
                "REDDIT_USER_AGENT", "osint-tool/1.0 (OSINT scraper)"
            ),
        )

    return get_adapter(platform, Path("sessions"), cfg)


def main():
    """Run scheduler or add targets."""
    parser = argparse.ArgumentParser(
        description="OSINT social media scheduler"
    )
    parser.add_argument(
        "--add",
        nargs=2,
        metavar=("PLATFORM", "USERNAME"),
        help="Add a target and exit",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=24,
        help="Polling interval in hours (for --add)",
    )
    parser.add_argument(
        "--db",
        default="osint.db",
        help="Database path (default: osint.db)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run one poll cycle and exit",
    )
    parser.add_argument(
        "--skip-preflight",
        action="store_true",
        help="Skip credential/dependency checks",
    )
    parser.add_argument(
        "--skip-snapchat-check",
        action="store_true",
        help="Don't check if Snapchat scraper is running",
    )
    args = parser.parse_args()

    db_path = Path(args.db)
    init_db(db_path)

    # Preflight checks (unless --skip-preflight)
    if not args.skip_preflight:
        errors, warnings = preflight(
            db_path, check_snapchat=not args.skip_snapchat_check
        )
        for w in warnings:
            print(f"WARN: {w}")
        if errors:
            for e in errors:
                print(f"ERROR: {e}")
            raise SystemExit(1)

    conn = connect(db_path)

    try:
        if args.add:
            platform, username = args.add
            cursor = conn.execute(
                "INSERT INTO targets (platform, username, added_at) "
                "VALUES (?, ?, datetime('now')) RETURNING id",
                (platform, username),
            )
            target_id = cursor.fetchone()[0]
            conn.execute(
                "INSERT INTO target_schedule (target_id, interval_hours, priority) "
                "VALUES (?, ?, ?)",
                (target_id, args.interval, 0),
            )
            conn.commit()
            print(f"Added {platform}:{username} (target_id={target_id})")
        else:
            client = ScraplingClient()
            sched = SerialScheduler(db_path, adapter_factory, client)
            if args.once:
                count = sched.run_once()
                print(f"Polled {count} target(s)")
            else:
                sched.run()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
