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
        raise NotImplementedError("Reddit is not supported: it blocks signed-out access")
