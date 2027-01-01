"""Platform-specific polling interval defaults.

Facebook intervals depend on authentication:
- Anonymous (no cookies): 72h (strict rate limits)
- Authenticated (cookies): 24h (normal cadence)

Reddit uses standard PRAW rate limits: 24h safe.

Other platforms use the scheduler's default_interval_hours (24h).
"""
import os

PLATFORM_INTERVALS = {
    "facebook": {
        "anonymous": 72.0,      # strict rate limits
        "authenticated": 24.0,  # normal cadence with cookies
    },
    "reddit": 24.0,             # PRAW rate limits generous; 24h safe
    # other platforms fall back to scheduler default
}


def _default_auth(platform: str) -> bool:
    """Best-effort auth check when caller doesn't specify.

    Only Facebook has an anonymous/authenticated split.
    Other platforms return True (use authenticated interval).
    """
    if platform == "facebook":
        return bool(os.environ.get("FB_COOKIES_FILE"))
    return True
