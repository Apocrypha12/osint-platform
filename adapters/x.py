"""X (Twitter), which shows nothing useful to signed-out visitors.

Reads through FxTwitter's free public API (docs.fxembed.com), or X's own paid API once the user has added a token.
"""
import os
import time
from datetime import datetime, timezone

import requests

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable
from models import Post, Profile

API = "https://api.x.com/2"
FREE_API = "https://api.fxtwitter.com/2"
REASONS = {
    401: "the token was rejected",
    402: "the account has no credit left",
    403: "this token may not read that",
    429: "too many requests, try again later",
}


class XAdapter(PlatformAdapter):
    platform = "x"
    capabilities = Capability.PROFILE | Capability.POSTS

    @property
    def paid(self) -> bool:
        return bool(os.environ.get("X_BEARER_TOKEN"))

    def get_profile(self, username: str) -> Profile:
        return self._official_profile(username) if self.paid else self._free_profile(username)

    def get_posts(self, profile: Profile, limit: int = None):
        """Yield the account's own posts newest first, without reposts."""
        return self._official_posts(profile) if self.paid else self._free_posts(profile)

    # -- FxTwitter -----------------------------------------------------------
    def _free(self, path: str, params: dict = None) -> dict:
        # When it is busy it also answers "not found" for accounts that exist.
        for wait in (3, 8, 0):
            response = requests.get(FREE_API + path, params=params, headers={"User-Agent": "osint-platform/0.1"}, timeout=40)
            if response.status_code == 200:
                return response.json()
            if (response.status_code != 404 and response.status_code < 500) or not wait:
                break
            time.sleep(wait)
        if response.status_code == 404:
            raise RuntimeError("the free X service cannot find this account. It may not exist, or the service is busy; try again later.")
        raise RuntimeError(f"the free X service is not answering ({response.status_code}). Try again later.")

    def _free_profile(self, username: str) -> Profile:
        user = self._free(f"/profile/{username}")["user"]
        return Profile(
            platform=self.platform,
            user_id=user["id"],
            username=user["screen_name"],
            display_name=user["name"],
            bio=user.get("description"),
            avatar_url=(user.get("avatar_url") or "").replace("_normal.", "_400x400.") or None,
            follower_count=user["followers"],
            following_count=user["following"],
            post_count=user["statuses"],
            is_private=user.get("protected", False),
        )

    def _free_posts(self, profile: Profile):
        """The full list is often down or stops after a page; the photo and video list is steady and fills in."""
        seen = set()
        incomplete = None
        for kind in ("statuses", "media"):
            cursor = None
            while True:
                try:
                    page = self._free(f"/profile/{profile.username}/{kind}", {"count": 20, **({"cursor": cursor} if cursor else {})})
                except RuntimeError as error:
                    if kind == "media":
                        raise
                    incomplete = error if not cursor else None
                    break
                own = [p for p in page["results"] if p["id"] not in seen and not p.get("reposted_by")
                       and p["author"]["screen_name"].lower() == profile.username.lower()]
                seen.update(p["id"] for p in own)
                yield from map(self._free_post, sorted(own, key=lambda p: int(p["id"]), reverse=True))
                following = (page.get("cursor") or {}).get("bottom")
                if not page["results"] or not following or following == cursor:
                    break
                cursor = following
        if incomplete and not seen:
            raise RuntimeError("the free X service cannot list text-only posts right now. Try again later.")

    @staticmethod
    def _free_post(item: dict) -> Post:
        files = (item.get("media") or {}).get("all") or []
        return Post(
            post_id=item["id"],
            url=item["url"],
            caption=item.get("text"),
            taken_at=datetime.fromtimestamp(item["created_timestamp"], tz=timezone.utc),
            like_count=item.get("likes"),
            comment_count=item.get("replies"),
            media_urls=[_sensible(f) for f in files],
            cover_url=(files[0].get("thumbnail_url") or files[0]["url"]) if files else None,
        )

    # -- X's own API ---------------------------------------------------------
    def _get(self, path: str, params: dict) -> dict:
        token = os.environ["X_BEARER_TOKEN"]
        response = requests.get(API + path, params=params, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        if response.status_code != 200:
            raise RuntimeError(f"X: {REASONS.get(response.status_code, 'request failed')} ({response.status_code})")
        return response.json()

    def _official_profile(self, username: str) -> Profile:
        user = self._get(f"/users/by/username/{username}", {
            "user.fields": "description,profile_image_url,protected,public_metrics",
        }).get("data")
        if not user:
            raise ProfileUnavailable(f"No X account found for {username}")
        counts = user["public_metrics"]
        return Profile(
            platform=self.platform,
            user_id=user["id"],
            username=user["username"],
            display_name=user["name"],
            bio=user.get("description"),
            avatar_url=(user.get("profile_image_url") or "").replace("_normal.", "_400x400.") or None,
            follower_count=counts["followers_count"],
            following_count=counts["following_count"],
            post_count=counts["tweet_count"],
            is_private=user.get("protected", False),
        )

    def _official_posts(self, profile: Profile):
        """X charges for every post read."""
        user_id = profile.user_id or self._official_profile(profile.username).user_id
        params = {
            "max_results": 50,
            "exclude": "retweets",
            "tweet.fields": "created_at,public_metrics,attachments",
            "expansions": "attachments.media_keys",
            "media.fields": "type,url,preview_image_url,variants",
        }
        while True:
            page = self._get(f"/users/{user_id}/tweets", params)
            media = {m["media_key"]: m for m in page.get("includes", {}).get("media", [])}
            for item in page.get("data", []):
                files = [media[key] for key in item.get("attachments", {}).get("media_keys", []) if key in media]
                yield Post(
                    post_id=item["id"],
                    url=f"https://x.com/{profile.username}/status/{item['id']}",
                    caption=item["text"],
                    taken_at=datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")),
                    like_count=item["public_metrics"]["like_count"],
                    comment_count=item["public_metrics"]["reply_count"],
                    media_urls=[url for url in map(_best, files) if url],
                    cover_url=next((m.get("url") or m.get("preview_image_url") for m in files), None),
                )
            following = page.get("meta", {}).get("next_token")
            if not following:
                return
            params["pagination_token"] = following


def _sensible(file: dict) -> str:
    """A video of about 720p; the original can be ten times the size."""
    sizes = [v for v in file.get("formats") or [] if v.get("container") == "mp4" and v.get("bitrate", 0) <= 3_000_000]
    return max(sizes, key=lambda v: v.get("bitrate", 0))["url"] if sizes else file["url"]


def _best(media: dict):
    videos = [v for v in media.get("variants", []) if v.get("content_type") == "video/mp4"]
    return max(videos, key=lambda v: v.get("bit_rate", 0))["url"] if videos else media.get("url")
