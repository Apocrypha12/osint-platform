"""Facebook adapter: GraphQL-based, no browser required."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterator

import facebook_gql_scraper as fgs

from adapter import PlatformAdapter, Capability, AuthRequired
from models import Profile, Post, Comment, FollowerRecord


def _int(v) -> int | None:
    """Parse metric strings: '123' / '6.9k' / '1.2M' → int."""
    if v is None:
        return None
    s = str(v).strip().lower().replace(",", "")
    mult = 1
    if s.endswith("k"):
        mult, s = 1_000, s[:-1]
    elif s.endswith("m"):
        mult, s = 1_000_000, s[:-1]
    try:
        return int(float(s) * mult)
    except ValueError:
        return None


def _from_epoch(ts) -> datetime | None:
    """Convert epoch timestamp to UTC datetime."""
    return datetime.fromtimestamp(int(ts), tz=timezone.utc) if ts else None


class FacebookAdapter(PlatformAdapter):
    """Facebook adapter using GraphQL directly (no browser)."""

    platform = "facebook"
    capabilities = (
        Capability.PROFILE
        | Capability.POSTS
        | Capability.COMMENTS
        | Capability.FOLLOWERS
        | Capability.MEDIA_DOWNLOAD
    )

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self._ctx = None

    def authenticate(self) -> bool:
        """Authenticate via cookies or anonymous."""
        cookies = (self.config or {}).get("cookies_file")
        self._ctx = fgs.FacebookContext(
            login=bool(cookies),
            cookies_file=cookies,
            quiet=True,
        )
        self._authed = True
        return True

    # -- profile -----------------------------------------------------------

    def get_profile(self, username: str) -> Profile:
        """Fetch profile by username."""
        user = fgs.Profile.from_username(self._ctx, username=username)
        return Profile(
            platform=self.platform,
            user_id=str(user.id),
            username=user.username or username,
            display_name=user.display_name,
            bio=user.biography,
            avatar_url=user.profile_picture_url,
            follower_count=_int(user.followers_count),
            following_count=_int(user.followees_count),
            raw={
                "category": user.category,
                "location": user.current_location,
                "hometown": user.hometown,
                "birthday": user.birthday,
                "relationship": user.relationship,
                "family": user.family,
                "links": user.links,
                "works": user.works,
                "colleges": user.colleges,
                "high_schools": user.high_schools,
                "hobbies": user.hobbies,
                "interests": user.interests,
                "travels": user.travels,
                "contacts": user.contacts,
                "is_verified": user.is_verified,
                "business_address": user.business_address,
                "business_hours": user.business_hours,
                "business_rating": user.business_rating,
            },
        )

    # -- posts -------------------------------------------------------------

    def get_posts(
        self, profile: Profile, limit: int | None = None
    ) -> Iterator[Post]:
        """Fetch posts for a profile."""
        user = fgs.Profile.from_user_id(self._ctx, user_id=profile.user_id)
        for i, p in enumerate(user.get_posts()):
            if limit is not None and i >= limit:
                break
            yield Post(
                platform=self.platform,
                post_id=str(p.id),
                author_id=profile.user_id,
                url=p.url,
                caption=p.text,
                like_count=p.reaction_count,
                comment_count=p.comments_count,
                taken_at=_from_epoch(p.creation_time),
                raw={"share_count": p.share_count},
            )

    # -- comments ----------------------------------------------------------

    def get_comments(
        self, post: Post, limit: int | None = None
    ) -> Iterator[Comment]:
        """Fetch comments for a post."""
        p = fgs.Post.from_post_id(self._ctx, post_id=post.post_id)
        for i, c in enumerate(p.get_comments()):
            if limit is not None and i >= limit:
                break
            yield Comment(
                platform=self.platform,
                comment_id=str(c.id),
                post_id=post.post_id,
                author_id=str(c.owner.id) if c.owner else "",
                author_username=c.owner.username if c.owner else None,
                text=c.text,
                like_count=c.reaction_count,
                created_at=_from_epoch(c.creation_time),
                raw={"reply_count": c.reply_count},
            )

    # -- followers ---------------------------------------------------------

    def get_followers(
        self, profile: Profile, limit: int | None = None
    ) -> list[FollowerRecord]:
        """Fetch follower list (requires cookies)."""
        if not (self.config or {}).get("cookies_file"):
            raise AuthRequired(
                "Facebook follower list requires a cookie file "
                "(set FB_COOKIES_FILE to facebook_cookies.json)"
            )
        user = fgs.Profile.from_user_id(self._ctx, user_id=profile.user_id)
        out: list[FollowerRecord] = []
        for i, f in enumerate(user.get_followers()):
            if limit is not None and i >= limit:
                break
            out.append(
                FollowerRecord(
                    platform=self.platform,
                    user_id=str(f.id),
                    username=f.username,
                    display_name=f.display_name,
                    avatar_url=f.profile_picture_url,
                )
            )
        return out
