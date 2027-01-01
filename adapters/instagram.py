"""Instagram adapter for OSINT collection."""
from datetime import timezone
from typing import Iterator

from adapter import PlatformAdapter, Capability
from models import Post, Profile


class InstagramAdapter(PlatformAdapter):
    """Instagram adapter using instaloader library."""

    platform = "instagram"
    capabilities = Capability.PROFILE | Capability.POSTS

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)

    def _load(self, username: str):
        import instaloader

        loader = instaloader.Instaloader(
            user_agent="OSINT/1.0", max_connection_attempts=1, request_timeout=30
        )
        return instaloader.Profile.from_username(loader.context, username)

    def get_posts(self, profile: Profile, limit: int = None) -> Iterator[Post]:
        """Yield posts newest first (pinned posts lead). Each one costs a request."""
        from download_post import media_items

        for post in self._load(profile.username).get_posts():
            yield Post(
                post_id=post.shortcode,
                url=f"https://www.instagram.com/p/{post.shortcode}/",
                caption=post.caption,
                taken_at=post.date_utc.replace(tzinfo=timezone.utc),
                like_count=post.likes,
                comment_count=post.comments,
                media_urls=[url for _, url in media_items(post)],
                cover_url=post.url,
                is_pinned=post.is_pinned,
            )

    def get_profile(self, username: str) -> Profile:
        """Get Instagram profile info."""
        try:
            profile = self._load(username)
            return Profile(
                platform=self.platform,
                user_id=str(profile.userid),
                username=profile.username,
                display_name=profile.full_name,
                bio=profile.biography,
                avatar_url=profile.profile_pic_url,
                follower_count=profile.followers,
                following_count=profile.followees,
                post_count=profile.mediacount,
                is_private=profile.is_private,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to get Instagram profile: {e}")
