"""SaaS adapter fallback."""
from adapter import PlatformAdapter, Capability
from models import Profile


class SaasAdapter(PlatformAdapter):
    """SaaS adapter for external service fallback."""
    platform = "saas"
    capabilities = Capability.PROFILE | Capability.POSTS | Capability.FOLLOWERS

    def get_profile(self, username: str) -> Profile:
        raise NotImplementedError("SaaS adapter not yet implemented")
