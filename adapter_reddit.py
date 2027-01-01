"""Reddit adapter: PRAW-based scraper for subreddits and redditors."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterator

import praw

from adapter import PlatformAdapter, Capability
from models import Profile, Post, Comment


class RedditAdapter(PlatformAdapter):
    """Reddit scraper using PRAW (official API).

    Clean API — no browser, no capture, no Cloudflare.
    Limitations:
    - No follower list (Reddit API doesn't expose it)
    - No stories or highlights
    - Livestream via separate streamer (scheduler can't do real-time)
    """

    platform = "reddit"
    capabilities = Capability.PROFILE | Capability.POSTS | Capability.COMMENTS

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self._reddit = None

    def authenticate(self) -> bool:
        """Authenticate with Reddit API credentials."""
        self._reddit = praw.Reddit(
            client_id=self.config.get("client_id"),
            client_secret=self.config.get("client_secret"),
            user_agent=self.config.get("user_agent", "osint-scraper/1.0"),
        )
        self._authed = True
        return True

    def get_profile(self, username: str) -> Profile:
        """Fetch redditor profile + subreddit (if exists)."""
        u = self._reddit.redditor(username)
        sub = u.subreddit

        return Profile(
            platform=self.platform,
            user_id=u.id,
            username=u.name,
            display_name=u.name,
            bio=sub.public_description if sub else None,
            follower_count=sub.subscribers if sub else None,
            raw={
                "created_utc": u.created_utc,
                "link_karma": u.link_karma,
                "comment_karma": u.comment_karma,
            },
        )

    def get_posts(
        self, profile: Profile, limit: int | None = None
    ) -> Iterator[Post]:
        """Fetch redditor's recent submissions."""
        u = self._reddit.redditor(profile.username)
        for s in u.submissions.new(limit=limit or 25):
            yield Post(
                platform=self.platform,
                post_id=s.id,
                author_id=profile.user_id,
                url=f"https://reddit.com{s.permalink}",
                caption=s.title,
                like_count=s.score,
                comment_count=s.num_comments,
                taken_at=datetime.fromtimestamp(s.created_utc, tz=timezone.utc),
                raw={
                    "subreddit": s.subreddit.display_name,
                    "selftext": s.selftext,  # Post body for text analysis
                },
            )

    def get_comments(self, post: Post, limit: int | None = None) -> Iterator[Comment]:
        """Fetch comments on a submission."""
        s = self._reddit.submission(id=post.post_id)
        s.comments.replace_more(limit=0)

        for c in s.comments.list()[: limit or 50]:
            if c.author is None:
                continue  # Skip deleted comments

            yield Comment(
                platform=self.platform,
                comment_id=c.id,
                post_id=post.post_id,
                author_id=str(c.author.id),
                author_username=str(c.author),
                text=c.body,
                like_count=c.score,
                created_at=datetime.fromtimestamp(c.created_utc, tz=timezone.utc),
            )

    def get_rate_limits(self) -> dict | None:
        """Return current Reddit API rate limits."""
        if not self._reddit:
            return None

        limits = self._reddit.auth.limits
        return {
            "remaining": limits["remaining"],
            "reset_timestamp": limits["reset_timestamp"],
        }
