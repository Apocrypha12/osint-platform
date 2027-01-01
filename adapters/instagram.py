"""Instagram adapter for OSINT collection."""
from adapter import PlatformAdapter, Capability
from models import Profile


class InstagramAdapter(PlatformAdapter):
    """Instagram adapter using instaloader library."""

    platform = "instagram"
    capabilities = (
        Capability.PROFILE
        | Capability.POSTS
        | Capability.FOLLOWERS
        | Capability.STORIES
        | Capability.HIGHLIGHTS
        | Capability.COMMENTS
    )

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self.L = None

    def get_profile(self, username: str) -> Profile:
        """Get Instagram profile info."""
        try:
            import instaloader
            L = instaloader.Instaloader(user_agent="OSINT/1.0")
            profile = L.get_profile(username)
            return Profile(
                platform=self.platform,
                user_id=str(profile.userid),
                username=profile.username,
                display_name=profile.full_name,
                bio=profile.biography,
                avatar_url=profile.profile_pic_url,
                follower_count=profile.follower_count,
                following_count=profile.following_count,
                post_count=profile.mediacount,
                is_private=profile.is_private,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to get Instagram profile: {e}")
