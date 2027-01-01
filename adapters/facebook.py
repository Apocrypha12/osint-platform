"""Facebook adapter for OSINT collection."""
from adapter import PlatformAdapter, Capability
from models import Profile


class FacebookAdapter(PlatformAdapter):
    """Facebook adapter (placeholder)."""
    platform = "facebook"
    capabilities = Capability.PROFILE | Capability.POSTS

    def get_profile(self, username: str) -> Profile:
        raise NotImplementedError("Facebook adapter not yet implemented")
