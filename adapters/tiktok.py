"""TikTok adapter: public profile info and videos."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from adapter import Capability, PlatformAdapter
from adapters.public_page import ProfileUnavailable, fetch
from models import Post, Profile

DATA_RE = re.compile(
    r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', re.DOTALL
)


class _Silent:
    """yt-dlp prints its errors as well as raising them; raising is enough."""
    def debug(self, message): pass
    warning = error = debug


class TikTokAdapter(PlatformAdapter):
    platform = "tiktok"
    capabilities = Capability.PROFILE | Capability.POSTS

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

    def get_posts(self, profile: Profile, limit: int = None):
        """Yield videos newest first (pinned ones may lead)."""
        try:
            with YoutubeDL({"quiet": True, "no_warnings": True, "logger": _Silent(), "extract_flat": True}) as reader:
                listing = reader.extract_info(f"https://www.tiktok.com/@{profile.username}", download=False, process=False)
                for item in listing["entries"]:
                    yield Post(
                        post_id=item["id"],
                        url=f"https://www.tiktok.com/@{profile.username}/video/{item['id']}",
                        caption=item.get("description") or item.get("title"),
                        taken_at=datetime.fromtimestamp(item["timestamp"], tz=timezone.utc) if item.get("timestamp") else None,
                        like_count=item.get("like_count") or None,  # the list often says 0 when it means unknown
                        comment_count=item.get("comment_count"),
                        cover_url=next((t["url"] for t in item.get("thumbnails") or []), None),
                    )
        except DownloadError as error:
            if "does not have any videos" in str(error):
                return
            raise RuntimeError(f"TikTok did not list the videos: {_plain(error)}")

    def save_media(self, post: Post, folder: Path) -> list[str] | None:
        """Save the cover and the video, and fill in the likes the list left out. None means try again later."""
        name = f"{post.post_id}_1.mp4"
        # Windows plays H.264 everywhere; TikTok's other files need a paid codec.
        options = {"quiet": True, "no_warnings": True, "logger": _Silent(), "noprogress": True, "outtmpl": str(folder / name),
                   "format": "b[vcodec^=h264]/b[vcodec^=avc]/b", "overwrites": True}
        try:
            cover = folder / f"{post.post_id}.jpg"
            if post.cover_url and not cover.exists():
                picture = requests.get(post.cover_url, timeout=60)
                picture.raise_for_status()
                cover.write_bytes(picture.content)
            with YoutubeDL(options) as reader:
                video = reader.extract_info(post.url)
        except requests.RequestException as error:
            print(f"  Cover for {post.post_id} not saved: {error}")
            return None
        except DownloadError as error:
            print(f"  Video {post.post_id} not saved: {_plain(error)}")
            return [] if "No video formats" in str(error) else None  # a photo post has no video
        post.like_count = video.get("like_count") or post.like_count
        post.comment_count = video.get("comment_count") or post.comment_count
        return [name] if (folder / name).exists() else []


def _plain(error) -> str:
    return re.sub(r"\x1b\[[\d;]*m|^ERROR: ", "", str(error)).split("; please report")[0][:200]
