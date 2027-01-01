"""
Example: track followers and export a profile manifest.
"""
from pathlib import Path
import logging

from adapter import PlatformAdapter
from registry import get_adapter
from tracker import FollowerTracker
from manifest import ManifestBuilder
from media_downloader import MediaDownloader
from db import init_db

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


def main():
    # Setup
    db_path = Path("./data/tracker.db")
    session_dir = Path("./sessions")
    media_dir = Path("./media")
    export_dir = Path("./exports")

    db_path.parent.mkdir(exist_ok=True)
    session_dir.mkdir(exist_ok=True)
    export_dir.mkdir(exist_ok=True)

    # Initialize DB
    schema_path = Path(__file__).parent / "schema.sql"
    init_db(db_path, schema_path)

    # Instagram credentials (would come from .env or secrets manager)
    ig_config = {
        "username": "your_ig_username",
        "password": "your_ig_password",
    }

    # 1. Track followers for a target
    log.info("=== Tracking Instagram followers ===")
    ig_adapter = get_adapter("instagram", session_dir, ig_config)
    ig_adapter.authenticate()

    tracker = FollowerTracker(db_path, ig_adapter, "instagram", "some_target_user")
    result = tracker.poll()
    log.info(f"Poll result: {result}")

    # 2. Export a full manifest (with media download)
    log.info("=== Exporting profile manifest ===")
    dl = MediaDownloader(db_path, media_dir)
    builder = ManifestBuilder(db_path, ig_adapter, "instagram", "some_target_user", dl)

    manifest = builder.build(
        include_posts=True,
        include_stories=True,
        include_highlights=True,
        post_limit=10,
    )

    # Export as JSON + HTML
    json_out = export_dir / f"{manifest.username}_manifest.json"
    html_out = export_dir / f"{manifest.username}_index.html"

    builder.export_json(manifest, json_out)
    builder.export_index_html(manifest, html_out)

    log.info(f"Exported manifest: {json_out}")
    log.info(f"Exported index: {html_out}")

    # 3. Query recent follow events
    log.info("=== Recent unfollow events ===")
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT event, username, display_name, detected_at
        FROM follow_events
        WHERE platform='instagram' AND username='some_target_user'
        ORDER BY detected_at DESC LIMIT 10
        """
    ).fetchall()

    for row in rows:
        log.info(f"  {row['detected_at']}: {row['event']} @{row['username']}")

    conn.close()


if __name__ == "__main__":
    main()
