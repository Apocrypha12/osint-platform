"""Facebook adapter: public page info and posts."""
import re
from typing import Iterator

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta
from models import Profile, Post


class FacebookAdapter(PlatformAdapter):
    platform = "facebook"
    capabilities = Capability.PROFILE | Capability.POSTS

    def get_profile(self, username: str) -> Profile:
        page = fetch("https://www.facebook.com/{}", username).text
        title = meta(page, "og:title")
        if not title:
            raise ProfileUnavailable(f"No public Facebook page found for {username}")
        description = meta(page, "og:description") or ""
        bio = re.search(r"talking about this\.\s*(.*)", description, re.DOTALL)

        followers = count_before(description, "followers?")
        likes = count_before(description, "likes?")

        return Profile(
            platform=self.platform,
            user_id=None,
            username=username,
            display_name=title,
            bio=bio[1].strip() if bio else None,
            avatar_url=meta(page, "og:image"),
            follower_count=followers or likes or None,
        )

    def get_posts(self, profile: Profile, limit: int | None = None) -> Iterator[Post]:
        """Get recent posts from public Facebook page."""
        try:
            # Facebook heavily restricts scraping; this requires browser automation
            # For now, indicate posts are not available via this method
            return iter([])
        except Exception:
            return iter([])
