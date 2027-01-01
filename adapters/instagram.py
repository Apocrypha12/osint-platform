"""Instagram adapter for OSINT collection."""
import html
from datetime import timezone
from typing import Iterator

import requests

from adapter import PlatformAdapter, Capability
from models import Post, Profile
from adapters.instagram_bypass import bypass
from adapters.public_page import ProfileUnavailable, count_before, fetch, meta


class InstagramAdapter(PlatformAdapter):
    """Instagram adapter using instaloader library."""

    platform = "instagram"
    capabilities = Capability.PROFILE | Capability.POSTS

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)

    def _load(self, username: str):
        import instaloader

        loader = instaloader.Instaloader(
            user_agent="OSINT/1.0", max_connection_attempts=1, request_timeout=30
        )
        try:
            return instaloader.Profile.from_username(loader.context, username)
        except instaloader.ProfileNotExistsException:
            if self._page_names_account(loader.context, username):
                raise RuntimeError(f"{username} exists, but Instagram shows it only after a login.") from None
            raise

    @staticmethod
    def _page_names_account(context, username: str) -> bool:
        """A restricted profile's page still has the account in its title. An unknown one does not."""
        with context.get_anonymous_session() as session:
            page = session.get(f"https://www.instagram.com/{username}/", timeout=30).text
        return f"(@{username.lower()})" in html.unescape(page).lower()

    @staticmethod
    def _post_count(profile):
        """instaloader has no post count without a login, but the public page states it."""
        if profile.mediacount is not None:
            return profile.mediacount
        try:
            page = fetch("https://www.instagram.com/{}/", profile.username).text
        except (requests.RequestException, ProfileUnavailable):
            return None
        return count_before(meta(page, "og:description") or "", "Posts?")

    def get_posts(self, profile: Profile, limit: int = None) -> Iterator[Post]:
        """Yield posts newest first (pinned posts lead). Each one costs a request."""
        from download_post import media_items

        for post in self._load(profile.username).get_posts():
            yield Post(
                post_id=post.shortcode,
                url=f"https://www.instagram.com/p/{post.shortcode}/",
                caption=post.caption,
                taken_at=post.date_utc.replace(tzinfo=timezone.utc),
                like_count=post.likes,
                comment_count=post.comments,
                media_urls=[url for _, url in media_items(post)],
                cover_url=post.url,
                is_pinned=post.is_pinned,
            )

    def get_profile(self, username: str) -> Profile:
        """Get Instagram profile info."""
        try:
            profile = self._load(username)
            return Profile(
                platform=self.platform,
                user_id=str(profile.userid),
                username=profile.username,
                display_name=profile.full_name,
                bio=profile.biography,
                avatar_url=profile.profile_pic_url,
                follower_count=profile.followers,
                following_count=profile.followees,
                post_count=self._post_count(profile),
                is_private=profile.is_private,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to get Instagram profile: {e}")

    def fetch_profile_status(self, username: str, session=None, disabled=None) -> dict:
        """Fetch profile and return status with optional bypass attempt.

        Returns:
            {
                "status": "ok" | "restricted" | "not_found" | "rate_limited",
                "user": Profile object or None,
                "attempts": list of bypass attempts (if restricted)
            }
        """
        try:
            profile = self._load(username)
            return {
                "status": "ok",
                "user": Profile(
                    platform=self.platform,
                    user_id=str(profile.userid),
                    username=profile.username,
                    display_name=profile.full_name,
                    bio=profile.biography,
                    avatar_url=profile.profile_pic_url,
                    follower_count=profile.followers,
                    following_count=profile.followees,
                    post_count=self._post_count(profile),
                    is_private=profile.is_private,
                ),
                "attempts": [],
            }
        except RuntimeError as e:
            if "exists, but Instagram shows it only after a login" not in str(e):
                return {"status": "error", "user": None, "error": str(e), "attempts": []}
            result = bypass(username, session=session, disabled=disabled)
            attempts = result.get("attempts", [])
            if result.get("ok") and result.get("user"):
                return {
                    "status": "ok",
                    "via_bypass": result["strategy"],
                    "user": self._profile_from_web_json(result["user"], username),
                    "attempts": attempts,
                }
            return {"status": "restricted", "user": None, "attempts": attempts}
        except Exception as e:
            if "429" in str(e) or "rate" in str(e).lower():
                return {"status": "rate_limited", "user": None, "attempts": []}
            if "does not exist" in str(e).lower() or "ProfileNotExists" in type(e).__name__:
                return {"status": "not_found", "user": None, "attempts": []}
            return {"status": "error", "user": None, "error": str(e), "attempts": []}

    def _profile_from_web_json(self, user: dict, username: str) -> Profile:
        """Map Instagram's web_profile_info user object onto a Profile."""
        def count(key):
            return (user.get(key) or {}).get("count", 0)

        return Profile(
            platform=self.platform,
            user_id=str(user.get("id") or user.get("pk") or ""),
            username=user.get("username") or username,
            display_name=user.get("full_name") or "",
            bio=user.get("biography") or "",
            avatar_url=user.get("profile_pic_url") or "",
            follower_count=count("edge_followed_by"),
            following_count=count("edge_follow"),
            post_count=count("edge_owner_to_timeline_media"),
            is_private=bool(user.get("is_private")),
        )
