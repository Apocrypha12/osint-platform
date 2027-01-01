"""Preflight validation for X adapter.

In preflight.py, add to credential checks:
"""

# Required credentials (platform must have all of these)
REQUIRED = {
    "instagram": ["INSTAGRAM_USERNAME", "INSTAGRAM_PASSWORD"],
    "tiktok": ["TIKTOK_SESSION"],
    "threads": ["THREADS_USERNAME", "THREADS_PASSWORD"],
    "snapchat": ["SNAPCHAT_COOKIES_FILE"],
    "facebook": ["FACEBOOK_EMAIL", "FACEBOOK_PASSWORD"],
    "reddit": ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT"],
    "x": ["X_BEARER_TOKEN"],  # NEW: X bearer token only
}

# Optional credentials (platform works in degraded mode without these)
OPTIONAL = {
    "instagram": ["INSTAGRAM_COOKIES_FILE"],
    "facebook": ["FACEBOOK_COOKIES_FILE"],
    # X has no optional credentials — bearer token is all or nothing
}

# Validation note for X:
# X_BEARER_TOKEN is a read-only app bearer token from developer.twitter.com
# Free tier: very limited (15 requests per 15 minutes)
# Paid tier: higher quotas but costs money
# Recommendation: Only use manual polling, don't put on scheduler at free tier
