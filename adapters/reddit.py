"""Reddit adapter for OSINT collection."""
from adapter import PlatformAdapter, Capability
from models import Profile


class RedditAdapter(PlatformAdapter):
    """Reddit adapter using PRAW library."""

    platform = "reddit"
    capabilities = Capability.PROFILE | Capability.POSTS | Capability.COMMENTS

    def __init__(self, session_dir, config=None, downloader=None):
        super().__init__(session_dir, config, downloader)
        self._reddit = None

    def get_profile(self, username: str) -> Profile:
        """Get Reddit user profile info."""
        try:
            import praw
            # Placeholder - requires PRAW credentials
            return Profile(
                platform=self.platform,
                user_id=username,
                username=username,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to get Reddit profile: {e}")
