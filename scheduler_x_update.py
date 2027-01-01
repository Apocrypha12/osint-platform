"""Scheduler intervals for X adapter.

In scheduler_intervals.py, add to PLATFORM_INTERVALS:
"""

# X (Twitter) API v2 rate limits
# Free tier: 15 requests per 15 minutes (very restrictive)
# Paid tiers: higher quotas

PLATFORM_INTERVALS = {
    "instagram": {"anonymous": 72.0, "authenticated": 24.0},
    "tiktok": 48.0,
    "threads": 24.0,
    "snapchat": 24.0,  # via scraper
    "facebook": {"anonymous": 72.0, "authenticated": 24.0},
    "reddit": 24.0,
    "x": 72.0,  # 72 hours (3 days) — respect free tier: 15 follower lookups/15min
}

# Rate limit details:
# - Free tier: 15 follower lookups per 15 minutes (very tight)
# - If polling X targets frequently, upgrade to paid tier
# - With paid tier: reduce to 24.0 or lower per your quota
# - Manual lookups still count against rate limit
