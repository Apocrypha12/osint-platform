# X (Twitter) API v2 Setup

**7th platform: Official X API v2 using xdk SDK.**

## Overview

- **Platform:** X (Twitter)
- **Auth:** Bearer token (app-only, read-only)
- **Coverage:** Profile, posts, followers
- **Rate limit:** Free tier 15 req/15min (very restrictive)
- **Cost:** Free tier limited, paid tiers available
- **Reliability:** Official API (most reliable)

## Getting Started

### 1. Create X Developer Account

1. Go to [developer.twitter.com](https://developer.twitter.com)
2. Apply for developer access (select "Making a bot" or appropriate use case)
3. Wait for approval (usually instant or within 24 hours)
4. Once approved, go to [developer.twitter.com/en/portal/dashboard](https://developer.twitter.com/en/portal/dashboard)

### 2. Create an App

1. Click "Create App"
2. Name your app (e.g., "osint-scraper")
3. Select "Read and write" permissions (actually just "Read" since we only scrape)
4. Choose your use case
5. Complete the setup

### 3. Generate Bearer Token

1. Go to your app's "Keys and tokens" tab
2. Under "Authentication Tokens and Keys":
   - Note the **API Key** (you may need this for other endpoints)
   - Note the **API Secret Key**
   - Click "Generate" next to "Bearer Token"
3. Copy the **Bearer Token** (starts with `AAAA...`)

### 4. Set Environment Variable

```bash
# On your machine (Linux/Mac):
export X_BEARER_TOKEN="AAAA..."

# On Windows (PowerShell):
$env:X_BEARER_TOKEN = "AAAA..."

# Or add to .env file:
X_BEARER_TOKEN=AAAA...
```

### 5. Test Connection

```python
from adapters.x import XAdapter

adapter = XAdapter(
    session_dir="/tmp",
    config={"bearer_token": "AAAA..."}
)
adapter.authenticate()

profile = adapter.get_profile("username")
print(profile)
```

## Usage

### Add to Scheduler

```bash
# Add an X target to schedule
python run_scheduler.py --add x @username --db osint.db

# Run once
python run_scheduler.py --once --db osint.db

# Override interval (hours)
python run_scheduler.py --add x @username --interval 24 --db osint.db
```

### Manual Lookup

```python
from adapters.x import XAdapter
from db import connect

adapter = XAdapter(session_dir="/tmp", config={"bearer_token": "AAAA..."})
adapter.authenticate()

# Get profile
profile = adapter.get_profile("elonmusk")
print(f"@{profile.username}: {profile.follower_count} followers")

# Get posts
for post in adapter.get_posts(profile, limit=10):
    print(f"{post.post_id}: {post.caption[:100]}")

# Get followers
followers = adapter.get_followers(profile, limit=100)
for f in followers:
    print(f"@{f.username}")
```

## Rate Limits

### Free Tier (Default)
- **User Lookup:** 300 requests / 15 minutes
- **User Tweets:** 300 requests / 15 minutes  
- **User Followers:** 15 requests / 15 minutes ⚠️
- **Total:** Very restrictive

### Recommendation: Don't Schedule Free Tier

Free tier is too limited for automated polling. Instead:
- Use **manual `get_profile()` calls only**
- Don't put X on the scheduler
- Respect the 15 req/15min follower limit

If you upgrade to paid tier, adjust `PLATFORM_INTERVALS["x"]` to match your quota.

## Free Tier Workaround

Only fetch what you need:

```python
# Fast (uses 1 profile lookup request)
profile = adapter.get_profile("username")

# Slower (uses 1 follower lookup request)
followers = adapter.get_followers(profile, limit=1)

# Cheaper alternative: use search endpoint (requires elevated access)
```

## Paid Tier

If you want full-scale X polling:
1. Apply for paid API tier on developer.twitter.com
2. Choose tier (Pro $200/mo, Premium $5000/mo, Enterprise custom)
3. Update `PLATFORM_INTERVALS["x"]` to aggressive value (e.g., 1.0 hour)
4. Same bearer token, no code changes needed

## Troubleshooting

### `AuthRequired: X API requires BEARER_TOKEN`
- X_BEARER_TOKEN not set in environment
- **Fix:** Export or set in .env file

### `User not found: username`
- Username doesn't exist or is protected
- **Fix:** Try another username

### Rate limit exceeded
- Hit 15 requests per 15 minutes
- **Fix:** Wait 15 minutes or upgrade to paid tier

### `xdk` import error
- xdk not installed
- **Fix:** `pip install xdk`

## Limitations

- **No replies endpoint** — X API v2 doesn't directly expose tweet replies (would need elevated access)
- **Followers very limited** — Only 15 req/15min on free tier
- **No comments** — Unlike other platforms, X doesn't have a comments table, only replies
- **Sample, not census** — Free tier forces small samples only

## Architecture Changes

X integrates like Reddit:
- No browser capture needed
- Official API with real contracts
- Bearer token auth (read-only)
- Adapter pattern same as others

New files:
- `adapters/x.py` — XAdapter class
- Updated registry, scheduler, preflight

## What You Get

### Profile
```python
@username
Display Name
Bio
Follower count
Following count
Tweet count
Avatar URL
```

### Posts
```
Tweet ID
Text content
Like count
Reply count
Created timestamp
URL (x.com/username/status/id)
```

### Followers
```
User ID
Username
Display name
Avatar URL
```

## Migration from scraper to official API

If you were scraping X with playwright:
1. Remove browser capture code
2. Add `X_BEARER_TOKEN` to environment
3. Replace adapter with XAdapter
4. Same schema, same queries — no database changes needed

## Production Notes

- ✅ Official API (most reliable)
- ✅ No browser dependencies
- ✅ Official contracts + support
- ⚠️ Paid at scale
- ⚠️ Very limited free tier
- ✅ Same adapter pattern as Reddit

**Status: Production-ready (free tier: manual lookup only)**

