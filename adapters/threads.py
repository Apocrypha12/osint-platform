"""Threads adapter: public profile info and the newest posts listed on it."""
import json
import re
import time
from datetime import datetime, timezone

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta
from models import Post, Profile

DATA_RE = re.compile(r'<script type="application/json"[^>]*>(.*?)</script>', re.DOTALL)
# Threads leaves the posts out of the page unless a browser is opening it.
BROWSER = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
}


def _listed(data):
    """Every post in the page's data, however deep it sits."""
    if isinstance(data, dict):
        for item in data.get("thread_items") or []:
            yield item["post"]
        data = data.values()
    if isinstance(data, (list, type({}.values()))):
        for value in data:
            yield from _listed(value)


def _image(media: dict) -> str | None:
    images = (media.get("image_versions2") or {}).get("candidates")
    return images[0]["url"] if images else None


def _file(media: dict) -> str | None:
    return media["video_versions"][0]["url"] if media.get("video_versions") else _image(media)


class ThreadsAdapter(PlatformAdapter):
    platform = "threads"
    capabilities = Capability.PROFILE | Capability.POSTS
    short_list = True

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

    def _scrolled(self, username: str) -> dict:
        """Posts the app found just before by scrolling the page (electron/threads_posts.js). Their links expire."""
        file = self.session_dir / f"threads_{username.lower()}.json"
        if not file.exists() or time.time() - file.stat().st_mtime > 3600:
            return {}
        return {post["pk"]: post for post in json.loads(file.read_text(encoding="utf-8"))}

    def get_posts(self, profile: Profile, limit: int = None):
        """Yield the person's own posts, newest first. Threads lists only the latest few to signed-out visitors."""
        posts, expected = self._scrolled(profile.username), 0
        for tab in ("", "/media"):  # the media tab reaches further back when recent posts are only text
            page = fetch("https://www.threads.com/@{}" + tab, profile.username, BROWSER).text
            expected = expected or count_before(meta(page, "og:description") or "", "Threads?")
            for block in DATA_RE.findall(page):
                if '"thread_items"' in block:
                    posts.update((post["pk"], post) for post in _listed(json.loads(block))
                                 if post["user"]["username"].lower() == profile.username.lower())
        if expected and not posts:
            raise RuntimeError("Threads did not show any posts this time. Try again later.")
        for post in sorted(posts.values(), key=lambda p: p["taken_at"], reverse=True):
            info = post.get("text_post_app_info") or {}
            files = [url for url in map(_file, post.get("carousel_media") or [post]) if url]
            yield Post(
                post_id=str(post["pk"]),
                url=f"https://www.threads.com/@{profile.username}/post/{post['code']}",
                caption=(post.get("caption") or {}).get("text"),
                taken_at=datetime.fromtimestamp(post["taken_at"], tz=timezone.utc),
                like_count=post.get("like_count"),
                comment_count=info.get("direct_reply_count"),
                media_urls=files,
                cover_url=next(filter(None, map(_image, post.get("carousel_media") or [post])), None),
                is_pinned=bool((info.get("pinned_post_info") or {}).get("is_pinned_to_profile")),
            )
