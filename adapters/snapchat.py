"""Snapchat adapter: public profile info and the videos listed on it."""
import hashlib
import json
import re
from datetime import datetime

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta
from models import Post, Profile

DATA_RE = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL)


def _listed(page: str) -> list:
    return [json.loads(block) for block in DATA_RE.findall(page)]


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
        person = next((d.get("mainEntity", {}) for d in _listed(page) if d.get("@type") == "ProfilePage"), {})
        return Profile(
            platform=self.platform,
            user_id=None,
            username=username,
            display_name=(meta(page, "og:title") or username).removesuffix(" on Snapchat"),
            bio=" | ".join(bio) or None,
            avatar_url=person.get("image") or meta(page, "og:image"),
            follower_count=count_before(description, "Subscribers?"),
        )

    def get_posts(self, profile: Profile, limit: int = None):
        """Yield the videos on the public profile, newest first. Snapchat lists only a selection."""
        page = fetch("https://www.snapchat.com/@{}", profile.username).text
        videos = {}
        for data in _listed(page):
            for entry in [data, *(x.get("item", x) for x in data.get("itemListElement", []))]:
                if entry.get("@type") == "VideoObject" and entry.get("url") and entry.get("uploadDate"):
                    videos[entry["url"]] = entry
        for video in sorted(videos.values(), key=lambda v: v["uploadDate"], reverse=True):
            counts = {c["interactionType"]["@type"]: c["userInteractionCount"]
                      for c in video.get("interactionStatistic", [])}
            name = video.get("name")
            yield Post(
                # Snapchat's own ids are too long for file names.
                post_id=hashlib.sha256(video["url"].encode()).hexdigest()[:20],
                url=video["url"],
                caption=None if name == "Spotlight Snap" else name,
                taken_at=datetime.fromisoformat(video["uploadDate"].replace("Z", "+00:00")),
                like_count=counts.get("LikeAction"),
                comment_count=counts.get("CommentAction"),
                media_urls=[video["contentUrl"]] if video.get("contentUrl") else [],
                cover_url=video.get("thumbnailUrl"),
            )
