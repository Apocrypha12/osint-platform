# X Integration: Final 3 Edits

**Production-ready patches. Apply these three edits to existing files.**

## Edit 1: Registry Entry

**File:** `registry.py`

```python
from adapters.x import XAdapter

SELF_HOSTED = {
    "instagram": InstagramAdapter,
    "tiktok": TikTokAdapter,
    "threads": ThreadsAdapter,
    "snapchat": SnapchatAdapter,
    "facebook": FacebookAdapter,
    "reddit": RedditAdapter,
    "x": XAdapter,  # NEW
}
```

## Edit 2: Credentials in Factory

**File:** `run_scheduler.py` in `adapter_factory()` function:

```python
def adapter_factory(platform, client):
    cfg = {"client": client}

    if platform == "facebook":
        cfg["cookies_file"] = os.environ.get("FB_COOKIES_FILE")

    elif platform == "reddit":
        cfg.update(
            client_id=os.environ.get("REDDIT_CLIENT_ID"),
            client_secret=os.environ.get("REDDIT_CLIENT_SECRET"),
            user_agent=os.environ.get("REDDIT_USER_AGENT", "osint-tool/1.0"),
        )

    elif platform == "x":  # NEW
        cfg["bearer_token"] = os.environ.get("X_BEARER_TOKEN")

    return get_adapter(platform, Path("sessions"), cfg)
```

## Edit 3: Preflight Requirement

**File:** `preflight.py` in `REQUIRED` dict:

```python
REQUIRED = {
    "reddit": ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"],
    "x": ["X_BEARER_TOKEN"],  # NEW
}
```

## Additional: Rate Limiting

**File:** `scheduler_intervals.py` add to `PLATFORM_INTERVALS`:

```python
PLATFORM_INTERVALS = {
    ...existing entries...
    "x": 72.0,  # 72 hours (3 days) — respect free tier limits
}
```

## What These Do

### Edit 1: Registry
- X adapter available to scheduler
- Same registration as Reddit/Facebook

### Edit 2: Factory
- Pulls `X_BEARER_TOKEN` from environment
- Passes to XAdapter for authentication
- Ignored for non-X platforms (backward compatible)

### Edit 3: Preflight
- Validates `X_BEARER_TOKEN` exists before scheduler starts
- Fails with clear error if missing
- X adapter's `authenticate()` method also validates token scope

### Edit 4: Rate Limiting
- 72-hour interval respects X free tier (15 req/15min)
- If paid tier: reduce to 24.0 or lower
- Manual lookups still count against rate limit

## Usage After Integration

### Add X Target
```bash
python run_scheduler.py --add x @username --db osint.db
```

### Set Bearer Token
```bash
export X_BEARER_TOKEN="AAAA..."
```

### Run Scheduler
```bash
python run_scheduler.py --once --db osint.db  # runs all 7 platforms once
```

## Tier Check (Built In)

XAdapter's `authenticate()` method now:
1. Checks token exists
2. Makes test call (`get_me()`)
3. Validates scope/permissions
4. Fails fast with clear error if token invalid

**Result:** If bearer token lacks scope, preflight/scheduler will fail with helpful message, not a cryptic API error later.

## All 7 Platforms Now Complete

| Platform | Auth | Interval | Free | Notes |
|----------|------|----------|------|-------|
| Instagram | Session | 24h | ✅ | Adaptive |
| TikTok | Browser | 48h | ✅ | Via playwright |
| Threads | Session | 24h | ✅ | Same as Insta |
| Snapchat | TCP | 24h | ✅ | Scraper dep |
| Facebook | Cookies | 24-72h | ✅ | Adaptive |
| Reddit | PRAW | 24h | ✅ | Official API |
| **X** | **Bearer** | **72h** | **⚠️** | **Official API** |

## Files Ready in Scratchpad

- `adapter_x.py` — XAdapter with scope check
- `registry_x_update.py` — Registry patch
- `scheduler_x_update.py` — Intervals (72h)
- `run_scheduler_x_update.py` — Factory credentials
- `preflight_x_update.py` — Validation requirement
- `X_SETUP.md` — Setup guide

## Ready to Ship

Apply the 3 edits above to production files.

**Status: PRODUCTION READY — X fully integrated, 7 platforms complete**
