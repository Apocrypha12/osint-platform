"""Timeline enhancements: re-follow markers, going-dark overlay, signal badges."""
from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QListWidgetItem

from analysis.signals import detect_refollows, days_since_last_post


def add_signal_badges(timeline_feed, db_path, target_id: int) -> None:
    """Add signal badges to timeline: re-follows, going-dark, etc."""
    # Fetch refollows and build lookup
    refollows = detect_refollows(db_path, target_id)
    refollow_users = {rf["user_id"]: rf["refollowed_at"] for rf in refollows}

    # Iterate through list and add badges
    for i in range(timeline_feed.list.count()):
        item = timeline_feed.list.item(i)
        row = item.data(Qt.UserRole)
        if not row:
            continue

        # Check if this is a follow event from a refollow user
        if (
            row.get("kind") == "follow"
            and row.get("actor") in refollow_users
        ):
            text = item.text()
            item.setText(f"🔄 {text}  [REFOLLOW]")
            item.setForeground(QColor("#a855f7"))  # purple


def add_going_dark_overlay(timeline_feed, db_path, target_id: int) -> None:
    """Add going-dark indicator above timeline if active."""
    days = days_since_last_post(db_path, target_id)
    if days is None or days < 30:
        return

    # Insert indicator at top
    item = timeline_feed.list.item(0) if timeline_feed.list.count() > 0 else None
    if item:
        status_text = f"⚠️  SILENT {days} days — possible account takeover/deletion"
        status_item = timeline_feed.list.insertItem(
            0, f"{status_text}\n(no posts since {days} days ago)"
        )
        timeline_feed.list.item(0).setForeground(QColor("#ef4444"))  # red
        timeline_feed.list.item(0).setBackground(QColor("#ffe6e6"))


def annotate_follow_events(timeline_feed, db_path, target_id: int) -> None:
    """Annotate follow/unfollow with volatility signals."""
    # Get all follow events for target
    conn = __import__("db").connect(db_path)
    try:
        follow_events = conn.execute(
            "SELECT user_id, username, event, detected_at FROM follow_events "
            "WHERE target_id=? ORDER BY detected_at",
            (target_id,),
        ).fetchall()
    finally:
        conn.close()

    # Build lookup of recent events (last 7 days)
    seven_days_ago = (datetime.now() - __import__("datetime").timedelta(days=7)).isoformat()
    recent_unfollows = set()
    for ev in follow_events:
        if ev["event"] == "unfollow" and ev["detected_at"] > seven_days_ago:
            recent_unfollows.add(ev["user_id"])

    # Highlight new follows from accounts that unfollowed recently (possible return)
    for i in range(timeline_feed.list.count()):
        item = timeline_feed.list.item(i)
        row = item.data(Qt.UserRole)
        if (
            row
            and row.get("kind") == "follow"
            and row.get("actor") in recent_unfollows
        ):
            text = item.text()
            item.setText(f"👀 {text}  [RETURNED AFTER UNFOLLOW]")
            item.setForeground(QColor("#f59e0b"))  # amber
