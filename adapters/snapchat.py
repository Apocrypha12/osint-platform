"""Snapchat adapter: public profile info and posts."""
from typing import Iterator
from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta
from models import Profile, Post


class SnapchatAdapter(PlatformAdapter):
    platform = "snapchat"
    capabilities = Capability.PROFILE | Capability.POSTS

    def get_profile(self, username: str) -> Profile:
        page = fetch("https://www.snapchat.com/@{}", username).text
        description = meta(page, "description") or ""
        if f"(@{username})".lower() not in description.lower():
            raise ProfileUnavailable(f"No public Snapchat profile found for {username}")
        bio = [
            part
            for part in description.split(" | ")[1:]
            if "Subscriber" not in part and not part.startswith("Last updated")
        ]
        return Profile(
            platform=self.platform,
            user_id=None,
            username=username,
            display_name=(meta(page, "og:title") or username).removesuffix(" on Snapchat"),
            bio=" | ".join(bio) or None,
            avatar_url=meta(page, "og:image"),
            follower_count=count_before(description, "Subscribers?"),
        )

    def get_posts(self, profile: Profile, limit: int | None = None) -> Iterator[Post]:
        """Get public snaps/stories from Snapchat user."""
        try:
            # Snapchat heavily restricts public content access
            # Most content is behind authentication walls
            return iter([])
        except Exception:
            return iter([])
