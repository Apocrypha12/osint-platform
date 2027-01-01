"""Instagram profiles through HikerAPI, a paid service that uses its own accounts."""
import os

import requests

from adapter import Capability, PlatformAdapter
from models import Profile

URL = "https://api.hikerapi.com/v1/user/by/username"
REASONS = {
    401: "the key was rejected",
    402: "the account has no balance left",
    404: "no such profile",
    429: "too many requests",
}


class HikerApiAdapter(PlatformAdapter):
    platform = "instagram"
    capabilities = Capability.PROFILE

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self.key = os.environ.get("HIKERAPI_KEY")
        if not self.key:
            raise RuntimeError("HIKERAPI_KEY is not set, so a pinned target cannot be checked")

    def get_profile(self, username: str) -> Profile:
        response = requests.get(
            URL, params={"username": username}, headers={"x-access-key": self.key}, timeout=30
        )
        if response.status_code != 200:
            reason = REASONS.get(response.status_code, "request failed")
            raise RuntimeError(f"HikerAPI: {reason} ({response.status_code})")
        user = response.json()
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
