"""
Telegram bot integration: alerts, queries, monitoring, live feed.

Connects to the scraper's SQLite database. Commands:
  /top_commenters @username
  /posting_heatmap @username
  /mutual @user1 @user2
  /status — scraper health
  /recent — last 20 follow events

Runs as a background service; sends alerts on new follow/unfollow events.
"""
from __future__ import annotations
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, ContextTypes
import sqlite3

from db import connect
from analysis import (
    posting_times_heatmap,
    top_commenters,
    mutual_connections,
    follow_volatility,
)


class OsintTelegramBot:
    def __init__(
        self,
        token: str,
        db_path: Path,
        alert_chat_id: int | None = None,
        feed_chat_id: int | None = None,
    ):
        """
        Args:
            token: Telegram bot token
            db_path: path to osint.db
            alert_chat_id: chat to send health alerts to (optional)
            feed_chat_id: channel to stream events to (optional)
        """
        self.token = token
        self.db_path = Path(db_path)
        self.alert_chat_id = alert_chat_id
        self.feed_chat_id = feed_chat_id
        self.last_event_id = self._get_max_event_id()
        self.last_post_event_id = self._get_max_post_event_id()

    def _get_max_event_id(self) -> int:
        """Get the highest follow_event ID we've already seen."""
        conn = connect(self.db_path)
        try:
            row = conn.execute("SELECT MAX(id) FROM follow_events").fetchone()
            return row[0] or 0
        finally:
            conn.close()

    def _get_max_post_event_id(self) -> int:
        """Get the highest post_event ID we've already seen."""
        conn = connect(self.db_path)
        try:
            row = conn.execute("SELECT MAX(id) FROM post_events").fetchone()
            return row[0] or 0
        finally:
            conn.close()

    # -- commands ---------------------------------------------------------
    async def cmd_top_commenters(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Top commenters on a target's posts."""
        if not context.args:
            await update.message.reply_text("Usage: /top_commenters @username")
            return

        username = context.args[0].lstrip("@")
        conn = connect(self.db_path)
        try:
            target = conn.execute(
                "SELECT id FROM targets WHERE username = ? LIMIT 1", (username,)
            ).fetchone()
            if not target:
                await update.message.reply_text(f"@{username} not tracked")
                return

            comms = top_commenters(self.db_path, target[0], limit=15)
            lines = [f"Top commenters on @{username}:"]
            for c in comms:
                lines.append(f"  @{c['author_username']}: {c['comments']} comments")
            await update.message.reply_text("\n".join(lines))
        finally:
            conn.close()

    async def cmd_posting_heatmap(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Posting times heatmap (weekday × hour)."""
        if not context.args:
            await update.message.reply_text("Usage: /posting_heatmap @username")
            return

        username = context.args[0].lstrip("@")
        conn = connect(self.db_path)
        try:
            target = conn.execute(
                "SELECT id FROM targets WHERE username = ? LIMIT 1", (username,)
            ).fetchone()
            if not target:
                await update.message.reply_text(f"@{username} not tracked")
                return

            heatmap = posting_times_heatmap(self.db_path, target[0])
            days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

            # Group by day
            by_day = {}
            for row in heatmap:
                day = days[row["weekday"]]
                if day not in by_day:
                    by_day[day] = []
                by_day[day].append((row["hour"], row["posts"]))

            lines = [f"Posting heatmap for @{username}:"]
            for day in days:
                if day not in by_day:
                    continue
                posts_per_hour = by_day[day]
                peak_hour, peak_count = max(posts_per_hour, key=lambda x: x[1])
                lines.append(f"  {day}: peak at {peak_hour:02d}:00 ({peak_count} posts)")

            await update.message.reply_text("\n".join(lines))
        finally:
            conn.close()

    async def cmd_mutual(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Mutual followers between two accounts."""
        if len(context.args) < 2:
            await update.message.reply_text("Usage: /mutual @user1 @user2")
            return

        user1 = context.args[0].lstrip("@")
        user2 = context.args[1].lstrip("@")

        conn = connect(self.db_path)
        try:
            t1 = conn.execute(
                "SELECT id FROM targets WHERE username = ? LIMIT 1", (user1,)
            ).fetchone()
            t2 = conn.execute(
                "SELECT id FROM targets WHERE username = ? LIMIT 1", (user2,)
            ).fetchone()

            if not t1 or not t2:
                await update.message.reply_text("One or both accounts not tracked")
                return

            mutual = mutual_connections(self.db_path, t1[0], t2[0])
            await update.message.reply_text(
                f"Mutual followers: {len(mutual)}\n"
                + "\n".join([f"  @{m['username']}" for m in mutual[:10]])
                + (f"\n  ... and {len(mutual) - 10} more" if len(mutual) > 10 else "")
            )
        finally:
            conn.close()

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Scraper health: recent polls, error rate."""
        conn = connect(self.db_path)
        try:
            # Last 10 runs
            runs = conn.execute(
                """
                SELECT platform, status, finished_at
                FROM scrape_runs
                ORDER BY started_at DESC
                LIMIT 10
                """
            ).fetchall()

            ok = sum(1 for r in runs if r["status"] == "ok")
            error = sum(1 for r in runs if r["status"] == "error")

            lines = [f"Scraper status: {ok}/10 ok, {error}/10 error"]

            # Recent errors
            errors = conn.execute(
                """
                SELECT platform, error, started_at
                FROM scrape_runs
                WHERE status = 'error'
                ORDER BY started_at DESC
                LIMIT 3
                """
            ).fetchall()
            if errors:
                lines.append("Recent errors:")
                for e in errors:
                    lines.append(f"  {e['platform']}: {e['error'][:50]}")

            await update.message.reply_text("\n".join(lines))
        finally:
            conn.close()

    async def cmd_recent(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Last 20 follow/unfollow events."""
        conn = connect(self.db_path)
        try:
            events = conn.execute(
                """
                SELECT event, username, detected_at
                FROM follow_events
                ORDER BY detected_at DESC
                LIMIT 20
                """
            ).fetchall()

            lines = ["Recent follow events:"]
            for e in events:
                emoji = "👤" if e["event"] == "follow" else "👤❌"
                lines.append(f"  {emoji} @{e['username']} ({e['event']}) — {e['detected_at']}")

            await update.message.reply_text("\n".join(lines))
        finally:
            conn.close()

    # -- monitoring -------------------------------------------------------
    async def monitor_loop(self, application: Application):
        """Run forever, checking for new follow/post events and scraper errors."""
        bot = Bot(token=self.token)

        while True:
            try:
                conn = connect(self.db_path)
                try:
                    # Follow events
                    new_events = conn.execute(
                        """
                        SELECT id, event, username, detected_at
                        FROM follow_events
                        WHERE id > ?
                        ORDER BY detected_at DESC
                        LIMIT 50
                        """,
                        (self.last_event_id,),
                    ).fetchall()

                    for e in new_events:
                        self.last_event_id = max(self.last_event_id, e["id"] or 0)
                        msg = f"{'📈 +1 follower' if e['event'] == 'follow' else '📉 -1 follower'} @{e['username']}"
                        if self.alert_chat_id:
                            await bot.send_message(self.alert_chat_id, msg)
                        if self.feed_chat_id:
                            await bot.send_message(self.feed_chat_id, msg)

                    # Post events (new posts and collabs)
                    new_post_events = conn.execute(
                        """
                        SELECT id, event, caption, url
                        FROM post_events
                        WHERE id > ?
                        ORDER BY detected_at DESC
                        LIMIT 50
                        """,
                        (self.last_post_event_id,),
                    ).fetchall()

                    for e in new_post_events:
                        self.last_post_event_id = max(self.last_post_event_id, e["id"] or 0)
                        emoji = "🤝" if e["event"] == "new_collab" else "📸"
                        caption = (e["caption"][:50] + "...") if e["caption"] and len(e["caption"]) > 50 else (e["caption"] or "(no caption)")
                        msg = f"{emoji} {e['event'].replace('_', ' ').title()}: {caption}\n{e['url']}"
                        if self.alert_chat_id:
                            await bot.send_message(self.alert_chat_id, msg)
                        if self.feed_chat_id:
                            await bot.send_message(self.feed_chat_id, msg)

                    # Check for scraper errors
                    if self.alert_chat_id:
                        error_runs = conn.execute(
                            """
                            SELECT platform, consecutive_failures FROM target_schedule
                            WHERE consecutive_failures >= 3
                            """
                        ).fetchall()

                        for run in error_runs:
                            msg = f"⚠️ {run['platform']}: {run['consecutive_failures']} consecutive failures"
                            await bot.send_message(self.alert_chat_id, msg)

                finally:
                    conn.close()

            except Exception as e:
                print(f"Monitor error: {e}")

            await asyncio.sleep(30)  # Check every 30 seconds

    def start(self):
        """Start the bot."""
        app = Application.builder().token(self.token).build()

        app.add_handler(CommandHandler("top_commenters", self.cmd_top_commenters))
        app.add_handler(CommandHandler("posting_heatmap", self.cmd_posting_heatmap))
        app.add_handler(CommandHandler("mutual", self.cmd_mutual))
        app.add_handler(CommandHandler("status", self.cmd_status))
        app.add_handler(CommandHandler("recent", self.cmd_recent))

        # Run monitor and bot together
        loop = asyncio.get_event_loop()
        loop.create_task(self.monitor_loop(app))
        app.run_polling()


if __name__ == "__main__":
    import os

    bot = OsintTelegramBot(
        token=os.environ["TELEGRAM_BOT_TOKEN"],
        db_path=Path("osint.db"),
        alert_chat_id=int(os.environ.get("TELEGRAM_ALERT_CHAT_ID", 0)) or None,
        feed_chat_id=int(os.environ.get("TELEGRAM_FEED_CHANNEL_ID", 0)) or None,
    )
    bot.start()
