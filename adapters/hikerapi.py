"""Instagram profiles and posts through HikerAPI, a paid service that uses its own accounts."""
import os
from datetime import datetime, timezone

import requests

from adapter import Capability, PlatformAdapter
from models import Post, Profile

API = "https://api.hikerapi.com"
REASONS = {
    401: "the key was rejected",
    402: "the account has no balance left",
    404: "no such account",
    429: "too many requests",
}


class HikerApiAdapter(PlatformAdapter):
    platform = "instagram"
    capabilities = Capability.PROFILE | Capability.POSTS

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self.key = os.environ.get("HIKERAPI_KEY")
        if not self.key:
            raise RuntimeError("HIKERAPI_KEY is not set, so a pinned target cannot be checked")

    def _get(self, path: str, params: dict) -> dict:
        response = requests.get(API + path, params=params, headers={"x-access-key": self.key}, timeout=60)
        if response.status_code != 200:
            reason = REASONS.get(response.status_code, "request failed")
            raise RuntimeError(f"HikerAPI: {reason} ({response.status_code})")
        return response.json()

    def get_profile(self, username: str) -> Profile:
        user = self._get("/v1/user/by/username", {"username": username})
        if not user.get("pk"):
            raise RuntimeError("HikerAPI returned no profile")
        return Profile(
            platform=self.platform,
            user_id=str(user["pk"]),
            username=user.get("username") or username,
            display_name=user.get("full_name") or "",
            bio=user.get("biography") or "",
            avatar_url=user.get("profile_pic_url_hd") or user.get("profile_pic_url") or "",
            follower_count=user.get("follower_count"),
            following_count=user.get("following_count"),
            post_count=user.get("media_count"),
            is_private=bool(user.get("is_private")),
        )

    def get_posts(self, profile: Profile):
        """Yield posts newest first (pinned posts lead). Each page of posts is one paid request."""
        user_id = profile.user_id or self.get_profile(profile.username).user_id
        cursor = None
        while True:
            page = self._get("/g2/user/medias", {"user_id": user_id, **({"next_page_id": cursor} if cursor else {})})
            items = (page.get("response") or {}).get("items")
            if items is None:
                raise RuntimeError("HikerAPI returned no list of posts")
            for item in items:
                yield self._post(item, user_id)
            following = page.get("next_page_id")
            if not following or following == cursor:
                return
            cursor = following

    @staticmethod
    def _post(item: dict, user_id: str) -> Post:
        code = item["code"]
        taken_at = item.get("taken_at") or item["1ltaken_at"]  # HikerAPI puts a type in front of some names
        files = [_largest(media) for media in item.get("carousel_media") or [item]]
        return Post(
            post_id=code,
            url=f"https://www.instagram.com/p/{code}/",
            caption=(item.get("caption") or {}).get("text"),
            taken_at=datetime.fromtimestamp(taken_at, tz=timezone.utc),
            like_count=item.get("like_count"),
            comment_count=item.get("comment_count"),
            media_urls=[url for url in files if url],
            cover_url=_picture(item) or _picture((item.get("carousel_media") or [{}])[0]),
            is_pinned=user_id in map(str, item.get("timeline_pinned_user_ids") or []),
        )


def _picture(media: dict):
    sizes = (media.get("image_versions2") or {}).get("candidates") or []
    return max(sizes, key=lambda size: size.get("width") or 0)["url"] if sizes else None


def _largest(media: dict):
    videos = media.get("video_versions") or []
    return videos[0]["url"] if videos else _picture(media)
