"""Reddit adapter for OSINT collection."""
import re
from adapter import PlatformAdapter, Capability, AuthRequired
from adapters.public_page import fetch, meta, ProfileUnavailable
from models import Profile, Post


class RedditAdapter(PlatformAdapter):
    """Reddit adapter using public profile scraping."""

    platform = "reddit"
    capabilities = Capability.PROFILE | Capability.POSTS

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)

    def get_profile(self, username: str) -> Profile:
        """Get Reddit user profile info from public profile page."""
        try:
            page = fetch("https://www.reddit.com/user/{}", username).text

            # Extract profile data from page metadata
            display_name = meta(page, "og:title") or username
            bio = meta(page, "og:description") or ""
            avatar_url = meta(page, "og:image")

            # Try to extract karma and post count from page text
            post_match = re.search(r'(\d+)\s+post', page, re.IGNORECASE)
            post_count = int(post_match.group(1)) if post_match else None

            if "u/" + username.lower() not in page.lower():
                raise ProfileUnavailable(f"No public Reddit profile found for {username}")

            return Profile(
                platform=self.platform,
                user_id=None,
                username=username,
                display_name=display_name.replace(" - Reddit", ""),
                bio=bio if bio and len(bio) > 10 else None,
                avatar_url=avatar_url,
                post_count=post_count,
            )
        except Exception as e:
            raise ProfileUnavailable(f"Failed to fetch Reddit profile: {str(e)}")

    def get_posts(self, profile: Profile, limit: int | None = None):
        """Get recent posts from Reddit user."""
        # Reddit blocks programmatic scraping of posts
        # For OSINT, use the official API or browser-based collection
        return []
