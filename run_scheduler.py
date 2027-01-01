"""Scheduler entry point: adapter factory, CLI, and SaaS fallback."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from db import connect, init_db
from download_post import download_post
from scheduler import SerialScheduler
from registry import get_adapter
from tracker import FollowerTracker
from preflight import preflight


def adapter_factory(platform: str) -> object:
    """Create adapter with platform-specific config."""
    cfg = {}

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


def save_posts(db_path: Path, target_id: int) -> None:
    conn = connect(db_path)
    target = conn.execute(
        "SELECT platform, username FROM targets WHERE id=?", (target_id,)
    ).fetchone()
    conn.close()
    if target is None:
        raise SystemExit(f"No target with id {target_id}")
    platform, username = target
    tracker = FollowerTracker(db_path, adapter_factory(platform), platform, username)
    try:
        result = tracker.poll_posts()
    except Exception as exc:
        raise SystemExit(f"Stopped early, posts so far are saved: {exc}")
    print(f"Done: {result['new']} new post(s) saved")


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
        "--posts",
        type=int,
        metavar="TARGET_ID",
        help="Save all posts of one target and exit",
    )
    parser.add_argument(
        "--download",
        nargs=2,
        metavar=("SHORTCODE", "FOLDER"),
        help="Download one Instagram post's photos and videos and exit",
    )
    args = parser.parse_args()

    if args.download:
        shortcode, folder = args.download
        try:
            # the app adds "code:" because a shortcode may start with "-"
            saved = download_post(shortcode.removeprefix("code:"), Path(folder))
        except Exception as exc:
            raise SystemExit(f"Download failed: {exc}")
        print(f"Saved {len(saved)} file(s) to {saved[0].parent}")
        return

    db_path = Path(args.db)
    init_db(db_path)

    if args.posts:
        save_posts(db_path, args.posts)
        return

    # Preflight checks (unless --skip-preflight)
    if not args.skip_preflight:
        errors, warnings = preflight(db_path)
        for w in warnings:
            print(f"WARN: {w}")
        if errors:
            for e in errors:
                print(f"ERROR: {e}")
            raise SystemExit(1)

    sched = SerialScheduler(db_path, adapter_factory)
    if args.add:
        platform, username = args.add
        sched.add_target(platform, username, interval_hours=args.interval)
        print(f"Added {platform}:{username}")
    elif args.once:
        count = sched.run_once()
        if count:
            print(f"Polled {count} target(s), {sched.failed} failed")
        else:
            print("No targets are due yet")
        if sched.failed:
            raise SystemExit(1)
    else:
        sched.run()


if __name__ == "__main__":
    main()
