"""Reddit livestream: real-time comment/submission streaming via PRAW."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import praw

from db import connect
from models import Comment, Post


class RedditStreamer:
    """Stream new comments/submissions for Reddit targets in real-time.

    PRAW's stream.submissions() and stream.comments() yield as they're posted.
    This is the only platform where true real-time is possible.

    Run in a separate long-running process, not in the serialized scheduler.

    Usage:
        streamer = RedditStreamer(db_path, client_id, client_secret, user_agent)
        streamer.stream_target_submissions("username")  # Blocks forever
    """

    def __init__(
        self,
        db_path: Path,
        client_id: str,
        client_secret: str,
        user_agent: str,
    ):
        self.db_path = db_path
        self.reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent,
        )

    def stream_target_submissions(self, username: str) -> None:
        """Stream new submissions from target redditor (forever)."""
        conn = connect(self.db_path)
        target_id = conn.execute(
            "SELECT id FROM targets WHERE platform=? AND username=?",
            ("reddit", username),
        ).fetchone()
        conn.close()

        if not target_id:
            raise ValueError(f"Target not found: reddit:{username}")

        target_id = target_id[0]
        user = self.reddit.redditor(username)

        print(f"Streaming submissions from {username}…")
        for submission in user.stream.submissions():
            conn = connect(self.db_path)
            try:
                conn.execute(
                    """INSERT OR IGNORE INTO posts
                       (target_id, platform, post_id, author_id, url, caption,
                        like_count, comment_count, taken_at, source)
                       VALUES (?, 'reddit', ?, ?, ?, ?, ?, ?, ?, 'stream')""",
                    (
                        target_id,
                        submission.id,
                        submission.author.id if submission.author else None,
                        f"https://reddit.com{submission.permalink}",
                        submission.title,
                        submission.score,
                        submission.num_comments,
                        datetime.fromtimestamp(
                            submission.created_utc, tz=timezone.utc
                        ).isoformat(),
                    ),
                )

                # Record post_created event
                conn.execute(
                    """INSERT OR IGNORE INTO post_events
                       (target_id, platform, post_id, event, detected_at)
                       VALUES (?, 'reddit', ?, 'post_created', ?)""",
                    (
                        target_id,
                        submission.id,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def stream_subreddit_comments(self, subreddit: str, target_authors: list[str]) -> None:
        """Stream all comments from subreddit, filter to target authors (forever)."""
        target_ids = {}
        conn = connect(self.db_path)
        for author in target_authors:
            row = conn.execute(
                "SELECT id FROM targets WHERE platform=? AND username=?",
                ("reddit", author),
            ).fetchone()
            if row:
                target_ids[author] = row[0]
        conn.close()

        if not target_ids:
            raise ValueError(f"No targets found: {target_authors}")

        sub = self.reddit.subreddit(subreddit)
        print(f"Streaming comments from r/{subreddit}…")

        for comment in sub.stream.comments():
            author = str(comment.author) if comment.author else None
            if author not in target_ids:
                continue

            target_id = target_ids[author]
            conn = connect(self.db_path)
            try:
                # Find the post this comment belongs to
                post_row = conn.execute(
                    "SELECT id FROM posts WHERE platform=? AND post_id=?",
                    ("reddit", comment.submission.id),
                ).fetchone()

                if not post_row:
                    # Post not in DB yet; skip this comment
                    continue

                post_id = post_row[0]

                conn.execute(
                    """INSERT OR IGNORE INTO comments
                       (target_id, platform, comment_id, post_id, author_id,
                        author_username, text, like_count, created_at)
                       VALUES (?, 'reddit', ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        target_id,
                        comment.id,
                        post_id,
                        str(comment.author.id),
                        author,
                        comment.body,
                        comment.score,
                        datetime.fromtimestamp(
                            comment.created_utc, tz=timezone.utc
                        ).isoformat(),
                    ),
                )

                # Record comment_created event
                conn.execute(
                    """INSERT OR IGNORE INTO post_events
                       (target_id, platform, post_id, event, detected_at)
                       VALUES (?, 'reddit', ?, 'comment_created', ?)""",
                    (
                        target_id,
                        comment.submission.id,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()


# Usage (run in separate process):
#
# if __name__ == "__main__":
#     streamer = RedditStreamer(
#         Path("osint.db"),
#         client_id="...",
#         client_secret="...",
#         user_agent="osint-scraper/1.0",
#     )
#     # Stream from one redditor
#     streamer.stream_target_submissions("username")
#
#     # Or stream subreddit, filter to targets
#     # streamer.stream_subreddit_comments("subreddit", ["user1", "user2"])
