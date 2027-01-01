# OSINT Platform - Social Media Platforms Guide

## Supported Platforms

The OSINT Platform supports **7 social media platforms** with varying levels of data collection capability.

### 1. **Instagram** ✅ Full Support
**Status:** Fully Implemented | **Type:** Self-Hosted Browser Automation

**Capabilities:**
- ✅ Profile: bio, followers, following, profile picture
- ✅ Posts: captions, likes, comments count, media URLs
- ✅ Comments: full comment text, author usernames, timestamps
- ✅ Stories: download story media
- ✅ Followers: follow/unfollow tracking

**How It Works:**
- Browser-based session automation with Electron webview
- Requires authenticated Instagram session
- Stores session cookies for persistence
- Can handle rate limiting with delays

**Setup:**
```bash
# Sign in through app UI
# Session automatically persisted
```

**Rate Limits:**
- 24-48 hours recommended between profile polls
- Stories expire after 24 hours

---

### 2. **TikTok** ✅ Full Support
**Status:** Fully Implemented | **Type:** Self-Hosted Browser Automation

**Capabilities:**
- ✅ Profile: bio, followers, verified status, avatar
- ✅ Posts: video info, captions, like/comment/share counts
- ✅ Comments: comment threads and sentiment

**How It Works:**
- Browser-based automated scrolling and data extraction
- Uses public API endpoints (no authentication required)
- Handles geographic restrictions with proxy support

**Setup:**
```bash
# No authentication needed
# Just add target username
```

**Rate Limits:**
- 48 hours recommended between polls

---

### 3. **X (Twitter)** ✅ API Support
**Status:** Fully Implemented | **Type:** Official API v2

**Capabilities:**
- ✅ Profile: followers, following, bio, verified status
- ✅ Posts: text, retweets, likes, replies
- ✅ Followers: list followers (rate-limited on free tier)
- ⚠️ Replies: limited on free tier

**How It Works:**
- Official X API v2 (requires developer account)
- Read-only bearer token (app-only authentication)
- No user authentication required
- Free tier: 15 requests per 15-minute window

**Setup:**
```bash
# 1. Get bearer token from developer.twitter.com
# 2. Set environment variable:
export X_BEARER_TOKEN="your_bearer_token"

# 3. Add targets normally through UI
```

**Config File:**
```json
{
  "x": {
    "bearer_token": "YOUR_TOKEN_HERE"
  }
}
```

**Rate Limits:**
- 72 hours (3 days) recommended on free tier
- Premium tier: higher limits

**Costs:**
- Free: limited queries
- Paid API: starts at $100/month for developer tier

---

### 4. **Reddit** ✅ Profile Only
**Status:** Partially Implemented | **Type:** Public Page Scraping

**Capabilities:**
- ✅ Profile: username, post count, karma (public data)
- ⚠️ Posts: restricted (Reddit blocks programmatic access)

**How It Works:**
- Scrapes public profile page metadata
- Extracts post count from visible page data
- No authentication required

**Limitations:**
- Reddit enforces strict terms against bots
- Post/comment scraping requires official API with app registration
- Most data is behind authentication walls

**Setup:**
```bash
# Just add target username
# Profile data fetched from public page
```

**Rate Limits:**
- 24-48 hours recommended (to respect robots.txt)

**To Access Posts:**
- Register as Reddit app: reddit.com/prefs/apps
- Use Python PRAW library (not in current build)

---

### 5. **Facebook** ⚠️ Profile Only
**Status:** Partially Implemented | **Type:** Public Page Scraping

**Capabilities:**
- ✅ Profile: page name, bio, followers, profile picture
- ⚠️ Posts: restricted (requires Page Access Token or user login)

**How It Works:**
- Scrapes public page metadata
- Extracts follower count from page metadata
- No authentication required for public pages

**Limitations:**
- Facebook heavily restricts scraping
- Most content requires authentication
- Access tokens are required for post collection

**Setup:**
```bash
# Just add target page name
# Profile data fetched from public page
```

**Rate Limits:**
- 24-72 hours recommended

**To Access Posts:**
- Need Facebook app with Page Access Token
- Requires Meta Platform policy compliance

---

### 6. **Threads** ⚠️ Profile Only
**Status:** Partially Implemented | **Type:** Public Page Scraping

**Capabilities:**
- ✅ Profile: username, bio, followers, thread count
- ⚠️ Posts: restricted (Meta API access required)

**How It Works:**
- Scrapes public profile page metadata
- Extracts profile information from og:meta tags
- Uses open graph data

**Limitations:**
- Threads is new; API access is limited
- Most content requires authentication
- Post access requires Meta Platform API

**Setup:**
```bash
# Just add @username
# Profile data fetched from public page
```

**Rate Limits:**
- 24-48 hours recommended

---

### 7. **Snapchat** ⚠️ Profile Only
**Status:** Partially Implemented | **Type:** Public Profile Scraping

**Capabilities:**
- ✅ Profile: username, display name, subscriber count, bio
- ⚠️ Stories: restricted (ephemeral content)

**How It Works:**
- Scrapes public Snapcode profile page
- Extracts metadata from public profiles
- No authentication for public profiles

**Limitations:**
- Most content is private/ephemeral
- Stories disappear after 24 hours
- No official public API

**Setup:**
```bash
# Add Snapchat username
# Public profile info fetched
```

**Rate Limits:**
- 48+ hours recommended

---

## Platform Comparison Matrix

| Platform | Profile | Posts | Comments | Followers | Auth | Notes |
|----------|---------|-------|----------|-----------|------|-------|
| Instagram | ✅ | ✅ | ✅ | ✅ | Required | Full browser automation |
| TikTok | ✅ | ✅ | ✅ | ⚠️ | Optional | Public API access |
| X/Twitter | ✅ | ✅ | ⚠️ | ⚠️ | API Token | Official API v2 |
| Reddit | ✅ | ⚠️ | ⚠️ | ❌ | Optional | Limited public scraping |
| Facebook | ✅ | ⚠️ | ⚠️ | ⚠️ | Token | Heavy restrictions |
| Threads | ✅ | ⚠️ | ❌ | ❌ | Optional | New platform, limited data |
| Snapchat | ✅ | ⚠️ | ❌ | ⚠️ | Optional | Ephemeral content |

Legend:
- ✅ = Fully supported
- ⚠️ = Partially supported or rate-limited
- ❌ = Not supported

---

## API Keys & Configuration

### Instagram
**Type:** Session-based (cookie persistence)
**Setup:** Sign in through app UI
**Renewal:** Automatic as long as session stays active

### TikTok
**Type:** Public API
**Setup:** No API key needed
**Rate Limits:** Automatic backoff

### X/Twitter
**Type:** Bearer Token (OAuth 2.0)
**Setup:** 
```bash
export X_BEARER_TOKEN="xxxxxxxx"
```
**Get Token:** [developer.twitter.com](https://developer.twitter.com/en/portal/dashboard)
**Cost:** Free tier available

### Reddit
**Type:** Optional (PRAW library)
**Setup:** 
```bash
export REDDIT_CLIENT_ID="xxx"
export REDDIT_CLIENT_SECRET="xxx"
```
**Get Credentials:** [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
**Recommended:** Use for post access only

### Facebook
**Type:** Page Access Token
**Setup:**
```bash
export FACEBOOK_PAGE_ACCESS_TOKEN="xxx"
```
**Get Token:** Facebook Developer Platform
**Note:** Restricted due to platform policies

### Threads
**Type:** Meta Platform API
**Setup:** Requires Meta Platform API access
**Status:** API access limited, check Meta docs

### Snapchat
**Type:** No public API
**Setup:** Public profile scraping only
**Note:** Cannot access private content

---

## Rate Limiting Guidelines

### Recommended Polling Intervals

| Platform | Free Tier | Premium |
|----------|-----------|---------|
| Instagram | 24-48 hrs | 12-24 hrs |
| TikTok | 48 hrs | 24 hrs |
| X/Twitter | 72 hrs | 24 hrs |
| Reddit | 24 hrs | 12 hrs |
| Facebook | 24-72 hrs | N/A |
| Threads | 24-48 hrs | N/A |
| Snapchat | 48+ hrs | N/A |

### Why Rate Limiting?
- **Respect platform ToS** - Avoid account bans
- **Avoid detection** - Prevents IP blocking
- **Reduce load** - Share infrastructure resources
- **Maximize reliability** - Fewer timeouts/errors

---

## Troubleshooting

### "Profile not found"
- Check username spelling (case-sensitive on some platforms)
- Ensure profile is public
- Try again in 5 minutes (may be rate-limited)

### "Authentication failed"
- Verify API token/credentials are set
- Check token hasn't expired
- Regenerate if needed

### "Rate limited"
- Wait before retrying
- Increase polling interval in Settings
- Consider upgrading API tier

### "No posts found"
- Platform may not support posts (check matrix above)
- User may have no public posts
- Posts may be deleted or private

---

## Future Enhancements

### Coming in v0.1.4+
- [ ] Reddit PRAW integration for posts
- [ ] Facebook Graph API v2 integration
- [ ] Threads API official support
- [ ] YouTube channel analysis
- [ ] LinkedIn (public) profile scraping
- [ ] Bluesky integration
- [ ] Mastodon federation support

---

## Legal & Ethical Considerations

⚠️ **Important:** Respect platform terms of service:

✅ **OK:**
- Public profile analysis
- Aggregating publicly available data
- Academic research (with consent)
- Security/OSINT authorized investigations

❌ **Not OK:**
- Scraping against platform ToS
- Impersonation or fake accounts
- Accessing private/restricted content
- Harassment or stalking
- Selling harvested data

---

## Contact & Support

For platform-specific issues:
- **Instagram:** Use platform's Help Center
- **X/Twitter:** [Developer Support](https://developer.twitter.com/en/support)
- **Reddit:** [r/help](https://www.reddit.com/r/help)
- **Others:** Check respective developer platforms

---

**Last Updated:** January 1, 2027  
**Platform Count:** 7 major platforms  
**API Integration Level:** Full (Instagram, TikTok, X) | Partial (Reddit, Facebook, Threads, Snapchat)
