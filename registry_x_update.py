"""Registry updates to add X adapter.

In registry.py, add to SELF_HOSTED dict:
"""

from adapters.x import XAdapter

# In SELF_HOSTED dict:
SELF_HOSTED = {
    "instagram": InstagramAdapter,
    "tiktok": TikTokAdapter,
    "threads": ThreadsAdapter,
    "snapchat": SnapchatAdapter,
    "facebook": FacebookAdapter,
    "reddit": RedditAdapter,
    "x": XAdapter,  # NEW: X (Twitter) API v2
}

# Config requirements (environment variables):
# X_BEARER_TOKEN - OAuth 2.0 app bearer token from developer.twitter.com
