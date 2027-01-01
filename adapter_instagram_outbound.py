"""Instagram adapter: outbound comments scanning."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from adapter import Profile, FollowerRecord, Comment


def get_following(self, profile: Profile, limit: int | None = None) -> list[FollowerRecord]:
    """Get accounts followed by the target (for outbound comment scanning)."""
    if not self._authed:
        raise AuthRequired("Instagram following list requires a logged-in session")

    import instaloader
    p = instaloader.Profile.from_username(self.L.context, profile.username)
    out: list[FollowerRecord] = []

    for i, f in enumerate(p.get_followees()):
        if limit is not None and i >= limit:
            break
        out.append(FollowerRecord(
            platform=self.platform,
            user_id=str(f.userid),
            username=f.username,
            display_name=f.full_name,
            avatar_url=f.profile_pic_url,
        ))
    return out


def get_outbound_comments(self, username: str, *,
                          max_accounts: int = 20,
                          posts_per_account: int = 5) -> list[Comment]:
    """Comments the target made on other people's posts.

    Instagram has no comments-by-user endpoint, so this samples the target's
    following list and scans recent posts for their user_id. Bounded by
    max_accounts x posts_per_account — run on demand, not on the schedule.

    Expensive: 20 × 5 = 100 posts, each with ~50 comments = ~5,000 records
    fetched to find maybe a handful of matches. This is a sample, not a census.
    """
    profile = self.get_profile(username)
    target_uid = profile.user_id
    following = self.get_following(profile, limit=max_accounts)

    out: list[Comment] = []
    for f in following:
        if not f.username:
            continue
        try:
            fp = self.get_profile(f.username)
            for post in self.get_posts(fp, limit=posts_per_account):
                for c in self.get_comments(post, limit=50):
                    if c.author_id == target_uid:
                        # Set post author (fp is the profile whose posts we're scanning)
                        c.post_author_id = fp.user_id
                        c.post_author_username = fp.username
                        out.append(c)
        except Exception:
            continue  # one bad account shouldn't kill the scan

    return out
