"""Facebook adapter: public page info."""
import re

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta
from models import Profile


class FacebookAdapter(PlatformAdapter):
    platform = "facebook"
    capabilities = Capability.PROFILE

    def get_profile(self, username: str) -> Profile:
        page = fetch("https://www.facebook.com/{}", username).text
        title = meta(page, "og:title")
        if not title:
            raise ProfileUnavailable(f"No public Facebook page found for {username}")
        description = meta(page, "og:description") or ""
        bio = re.search(r"talking about this\.\s*(.*)", description, re.DOTALL)
        return Profile(
            platform=self.platform,
            user_id=None,
            username=username,
            display_name=title,
            bio=bio[1].strip() if bio else None,
            avatar_url=meta(page, "og:image"),
            follower_count=count_before(description, "followers?"),
        )
