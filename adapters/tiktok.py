"""TikTok adapter: public profile info."""
import json
import re

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, fetch
from models import Profile

DATA_RE = re.compile(
    r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', re.DOTALL
)


class TikTokAdapter(PlatformAdapter):
    platform = "tiktok"
    capabilities = Capability.PROFILE

    def get_profile(self, username: str) -> Profile:
        match = DATA_RE.search(fetch("https://www.tiktok.com/@{}", username).text)
        if not match:
            raise RuntimeError("TikTok did not return profile data")
        detail = json.loads(match[1])["__DEFAULT_SCOPE__"].get("webapp.user-detail", {})
        if "userInfo" not in detail:
            raise ProfileUnavailable(f"No public TikTok profile found for {username}")
        user = detail["userInfo"]["user"]
        stats = detail["userInfo"].get("statsV2") or detail["userInfo"]["stats"]
        return Profile(
            platform=self.platform,
            user_id=user["id"],
            username=user["uniqueId"],
            display_name=user["nickname"],
            bio=user["signature"],
            avatar_url=user["avatarLarger"],
            follower_count=int(stats["followerCount"]),
            following_count=int(stats["followingCount"]),
            post_count=int(stats["videoCount"]),
            is_private=user["privateAccount"],
        )
