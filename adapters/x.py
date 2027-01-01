"""X (Twitter) through its official API, with the user's own token. X shows nothing useful to signed-out visitors."""
import os
from datetime import datetime

import requests

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable
from models import Post, Profile

API = "https://api.x.com/2"
REASONS = {
    401: "the token was rejected",
    402: "the account has no credit left",
    403: "this token may not read that",
    429: "too many requests, try again later",
}


class XAdapter(PlatformAdapter):
    platform = "x"
    capabilities = Capability.PROFILE | Capability.POSTS
    paid = True

    def _get(self, path: str, params: dict) -> dict:
        token = os.environ.get("X_BEARER_TOKEN")
        if not token:
            raise RuntimeError("X needs your own API token. Run scripts/set_x_token.ps1 to add it.")
        response = requests.get(API + path, params=params, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        if response.status_code != 200:
            raise RuntimeError(f"X: {REASONS.get(response.status_code, 'request failed')} ({response.status_code})")
        return response.json()

    def get_profile(self, username: str) -> Profile:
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

    def get_posts(self, profile: Profile, limit: int = None):
        """Yield posts newest first, without reposts. X charges for every post read."""
        user_id = profile.user_id or self.get_profile(profile.username).user_id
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


def _best(media: dict):
    videos = [v for v in media.get("variants", []) if v.get("content_type") == "video/mp4"]
    return max(videos, key=lambda v: v.get("bit_rate", 0))["url"] if videos else media.get("url")
