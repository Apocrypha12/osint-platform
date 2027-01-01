"""TikTok adapter for OSINT collection."""
from adapter import PlatformAdapter, Capability
from models import Profile


class TikTokAdapter(PlatformAdapter):
    """TikTok adapter (placeholder)."""
    platform = "tiktok"
    capabilities = Capability.PROFILE | Capability.POSTS

    def get_profile(self, username: str) -> Profile:
        raise NotImplementedError("TikTok adapter not yet implemented")
