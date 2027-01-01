"""Threads adapter: public profile info."""
import re

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta
from models import Profile


class ThreadsAdapter(PlatformAdapter):
    platform = "threads"
    capabilities = Capability.PROFILE

    def get_profile(self, username: str) -> Profile:
        page = fetch("https://www.threads.com/@{}", username).text
        title = meta(page, "og:title") or ""
        handle = f"(@{username})"
        if handle.lower() not in title.lower():
            raise ProfileUnavailable(f"No public Threads profile found for {username}")
        description = meta(page, "og:description") or ""
        bio = re.search(r"Threads • (.*?)\s*See the latest conversations with", description, re.DOTALL)
        return Profile(
            platform=self.platform,
            user_id=None,
            username=username,
            display_name=title[: title.lower().index(handle.lower())].strip(),
            bio=bio[1].removesuffix(".") if bio else None,
            avatar_url=meta(page, "og:image"),
            follower_count=count_before(description, "Followers?"),
            post_count=count_before(description, "Threads?"),
        )
