"""Snapchat adapter for OSINT collection."""
from adapter import PlatformAdapter, Capability
from models import Profile


class SnapchatAdapter(PlatformAdapter):
    """Snapchat adapter (placeholder)."""
    platform = "snapchat"
    capabilities = Capability.PROFILE | Capability.STORIES

    def get_profile(self, username: str) -> Profile:
        raise NotImplementedError("Snapchat adapter not yet implemented")
