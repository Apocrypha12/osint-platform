"""Threads adapter for OSINT collection."""
from adapter import PlatformAdapter, Capability
from models import Profile


class ThreadsAdapter(PlatformAdapter):
    """Threads adapter (placeholder)."""
    platform = "threads"
    capabilities = Capability.PROFILE | Capability.POSTS

    def get_profile(self, username: str) -> Profile:
        raise NotImplementedError("Threads adapter not yet implemented")
