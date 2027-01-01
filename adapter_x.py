"""X (Twitter) API v2 adapter using xdk SDK."""
from __future__ import annotations

from typing import Iterator

from xdk import Client

from adapter import PlatformAdapter, Capability, AuthRequired
from models import Profile, Post, FollowerRecord, Comment


class XAdapter(PlatformAdapter):
    """X API v2 adapter (official API, not scraper)."""

    platform = "x"
    capabilities = (
        Capability.PROFILE
        | Capability.POSTS
        | Capability.FOLLOWERS
        | Capability.COMMENTS
    )

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self._client: Client | None = None
        self._authed = False

    def authenticate(self) -> bool:
        """Authenticate with X API v2 using bearer token (app-only read)."""
        bearer_token = self.config.get("bearer_token")
        if not bearer_token:
            raise AuthRequired("X API requires X_BEARER_TOKEN environment variable")

        try:
            self._client = Client(bearer_token=bearer_token)
            # Test token validity by making a simple request
            # This also checks if token has proper scope
            self._client.get_me()
            self._authed = True
            return True
        except Exception as e:
            raise AuthRequired(
                f"X API authentication failed: {e}\n"
                f"Check that X_BEARER_TOKEN is valid and has user read scope"
            )

    def get_profile(self, username: str) -> Profile:
        """Get user profile by username."""
        if not self._authed or not self._client:
            raise AuthRequired("X profile lookup requires authentication")

        u = self._client.get_user(username=username)
        if not u or not u.data:
            raise ValueError(f"User not found: {username}")

        user = u.data
        metrics = user.public_metrics or {}

        return Profile(
            platform=self.platform,
            user_id=user.id,
            username=user.username,
            display_name=user.name,
            bio=user.description,
            avatar_url=user.profile_image_url,
            follower_count=metrics.get("followers_count", 0),
            following_count=metrics.get("following_count", 0),
            post_count=metrics.get("tweet_count", 0),
            raw=user.to_dict() if hasattr(user, "to_dict") else {},
        )

    def get_posts(self, profile: Profile, limit: int | None = None) -> Iterator[Post]:
        """Get recent posts from user."""
        if not self._authed or not self._client:
            raise AuthRequired("X posts lookup requires authentication")

        max_results = limit or 10
        tweets = self._client.get_users_tweets(
            id=profile.user_id,
            max_results=min(max_results, 100),
            tweet_fields=["created_at", "public_metrics", "author_id"],
        )

        if not tweets or not tweets.data:
            return

        for tweet in tweets.data:
            metrics = tweet.public_metrics or {}
            yield Post(
                platform=self.platform,
                post_id=tweet.id,
                author_id=profile.user_id,
                url=f"https://x.com/{profile.username}/status/{tweet.id}",
                caption=tweet.text,
                like_count=metrics.get("like_count", 0),
                comment_count=metrics.get("reply_count", 0),
                taken_at=tweet.created_at,
                raw=tweet.to_dict() if hasattr(tweet, "to_dict") else {},
            )

    def get_followers(self, profile: Profile, limit: int | None = None) -> list[FollowerRecord]:
        """Get follower list (may be rate-limited on free tier)."""
        if not self._authed or not self._client:
            raise AuthRequired("X followers lookup requires authentication")

        max_results = limit or 100
        followers = self._client.get_users_followers(
            id=profile.user_id,
            max_results=min(max_results, 100),
            user_fields=["profile_image_url"],
        )

        out: list[FollowerRecord] = []
        if followers and followers.data:
            for user in followers.data:
                out.append(
                    FollowerRecord(
                        platform=self.platform,
                        user_id=user.id,
                        username=user.username,
                        display_name=user.name,
                        avatar_url=user.profile_image_url,
                    )
                )
        return out

    def get_comments(self, post: Post, limit: int | None = None) -> list[Comment]:
        """Get replies to a tweet (X API v2 doesn't directly expose replies)."""
        # X API v2 requires search or conversation thread endpoints
        # For now, return empty — replies require elevated access and additional queries
        return []

    def get_rate_limits(self) -> dict:
        """Get current rate limit status from X API."""
        if not self._authed or not self._client:
            return {}

        # X API rate limits are returned in response headers
        # This would require accessing client internals or making a dummy request
        return {
            "note": "X API v2 free tier is very limited",
            "recommendation": "Use bearer token for read-only profile/posts/followers",
        }
