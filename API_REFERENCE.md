# OSINT Platform API Reference

## Overview

The OSINT platform provides a comprehensive API for managing targets, collecting data, and performing analysis across 7 social media platforms.

## IPC API (Electron)

All React components access the backend via `window.api` IPC calls:

```javascript
// All calls are Promise-based
const result = await window.api.methodName(params);
```

### Target Management

#### `addTarget(payload)`
Add a new target to track.

**Params:**
- `platform` (string): Platform name (instagram, reddit, tiktok, etc.)
- `username` (string): Target username
- `interval` (number, optional): Polling interval in hours (default: 24)

**Returns:**
```json
{ "ok": true, "id": 123 }
```

#### `getTargets()`
Get all tracked targets.

**Returns:**
```json
[
  {
    "id": 1,
    "platform": "instagram",
    "username": "username",
    "added_at": "2027-01-01T00:00:00Z",
    "interval_hours": 24
  }
]
```

#### `deleteTarget(id)`
Remove a target from tracking.

**Params:**
- `id` (number): Target ID

**Returns:**
```json
{ "ok": true }
```

### Profile & Content

#### `getProfile(targetId)`
Get latest profile snapshot for a target.

**Returns:**
```json
{
  "id": 1,
  "target_id": 1,
  "username": "username",
  "bio": "Bio text",
  "follower_count": 1000,
  "following_count": 500,
  "post_count": 100,
  "is_private": false,
  "captured_at": "2027-01-01T00:00:00Z"
}
```

#### `getPosts(targetId)`
Get all posts for a target.

**Returns:**
```json
[
  {
    "id": 1,
    "target_id": 1,
    "post_id": "ABC123",
    "caption": "Post caption",
    "media_count": 1,
    "likes": 500,
    "comments": 50,
    "url": "https://instagram.com/p/ABC123/",
    "taken_at": "2027-01-01T00:00:00Z"
  }
]
```

#### `getComments(shortcode, cursor)`
Get comments on a post.

**Params:**
- `shortcode` (string): Instagram post shortcode
- `cursor` (string, optional): Pagination cursor

**Returns:**
```json
{
  "ok": true,
  "comments": [
    {
      "id": "comment_1",
      "author": "commenter",
      "text": "Nice post!",
      "likes": 10,
      "timestamp": "2027-01-01T00:00:00Z"
    }
  ],
  "cursor": "next_page_cursor"
}
```

### Analysis & Insights

#### `getInsights(targetId)`
Generate AI-powered profile analysis (9 modules).

**Params:**
- `targetId` (number): Target ID

**Returns:**
```json
{
  "mbti": "ENFP",
  "persona": "Micro-Influencer",
  "lifestyle": "Adventurer",
  "location": "Los Angeles",
  "interests": ["travel", "photography", "fitness"],
  "patterns": {
    "posting_frequency": 25,
    "engagement_trend": "growing"
  },
  "engaged_accounts": [
    { "username": "friend1", "comment_count": 15 },
    { "username": "friend2", "comment_count": 12 }
  ],
  "psychological_profile": {
    "archetype": "Creator",
    "communication_style": "Visual and personal",
    "engagement_level": "High"
  }
}
```

**Credits:** 5 credits per refresh

#### `analyzeSentiment(targetId)`
Analyze sentiment of comments on a target's posts.

**Params:**
- `targetId` (number): Target ID

**Returns:**
```json
{
  "sentiment_data": [
    {
      "comment_id": "comment_1",
      "sentiment": "positive"
    }
  ],
  "summary": {
    "total_comments": 100,
    "positive_count": 70,
    "negative_count": 15,
    "neutral_count": 15,
    "positive_ratio": 0.7,
    "avg_sentiment_score": 0.55,
    "top_commenter": "most_active_user"
  }
}
```

**Credits:** 2 credits per analysis

### Credits System

#### `getCreditsBalance(userId)`
Get user's credit balance.

**Params:**
- `userId` (number): User ID

**Returns:**
```json
{
  "ok": true,
  "balance": 1500
}
```

#### `grantCredits(payload)`
Grant credits to a user (after successful Stripe payment).

**Params:**
- `userId` (number): User ID
- `credits` (number): Number of credits to grant
- `cents` (number): Amount in cents
- `stripeSessionId` (string): Stripe session ID (for idempotency)

**Returns:**
```json
{
  "ok": true,
  "new_balance": 2500,
  "credits_granted": 1000
}
```

### Free Tools

#### `storyViewer(username)`
View stories from a public profile (no auth required).

**Params:**
- `username` (string): Instagram username

**Returns:**
```json
{
  "username": "username",
  "stories": [
    {
      "id": "story_1",
      "url": "https://instagram.com/username/stories/",
      "posted_at": "2027-01-01T00:00:00Z"
    }
  ],
  "story_count": 1
}
```

#### `postViewer(username, postId)`
View posts from a public profile (no auth required).

**Params:**
- `username` (string): Instagram username
- `postId` (string, optional): Specific post ID

**Returns:**
```json
{
  "username": "username",
  "post_id": "latest",
  "posts": [
    {
      "id": "post_1",
      "caption": "Post caption",
      "likes": 1000,
      "comments": 50,
      "url": "https://instagram.com/p/ABC123/",
      "posted_at": "2027-01-01T00:00:00Z"
    }
  ],
  "post_count": 1
}
```

#### `hashtagGenerator(seedText)`
Generate relevant hashtags from text (no auth required).

**Params:**
- `seedText` (string): Seed text (max 500 chars)

**Returns:**
```json
{
  "input": "travel photography tips",
  "hashtags": ["#travel", "#photography", "#tips"],
  "suggestions": ["#traveltips", "#photographytips"]
}
```

### Settings

#### `saveSettings(settings)`
Save application settings to database.

**Params:**
```javascript
{
  "pollingInterval": 24,      // hours
  "maxConcurrent": 1,         // concurrent pollers
  "mediaDownload": true,      // auto-download media
  "telegramBot": false,       // enable Telegram alerts
  "botToken": "",             // Telegram bot token
  "notifications": true       // enable in-app notifications
}
```

**Returns:**
```json
{ "ok": true }
```

#### `loadSettings()`
Load saved settings from database.

**Returns:**
```javascript
{
  "pollingInterval": 24,
  "maxConcurrent": 1,
  "mediaDownload": true,
  "telegramBot": false,
  "botToken": "",
  "notifications": true
}
```

### Scheduler

#### `runScheduler()`
Run a single poll cycle.

**Returns:**
```json
{
  "ok": true,
  "output": "Polled 10 targets..."
}
```

#### `stopScheduler()`
Stop the currently running scheduler.

**Returns:**
```javascript
void
```

#### `fetchPosts(targetId)`
Fetch posts for a specific target.

**Params:**
- `targetId` (number): Target ID

**Returns:**
```json
{
  "ok": true,
  "output": "Downloaded 15 posts..."
}
```

### Utilities

#### `getStats()`
Get platform-wide statistics.

**Returns:**
```json
{
  "totalTargets": 50,
  "totalProfiles": 150,
  "totalPosts": 5000,
  "totalFollowers": 500000,
  "lastPoll": "2027-01-01T12:00:00Z"
}
```

#### `getActivity()`
Get recent scraping activity.

**Returns:**
```json
[
  {
    "id": 1,
    "status": "success",
    "error": null,
    "started_at": "2027-01-01T12:00:00Z",
    "platform": "instagram",
    "username": "target_user"
  }
]
```

## Python API

For backend development, use the Python modules directly:

```python
from registry import get_adapter
from db import init_db, connect
from tracker import FollowerTracker

# Initialize database
db_path = Path("osint.db")
init_db(db_path)

# Create adapter for platform
adapter = get_adapter("instagram", Path("sessions"))

# Track a profile
tracker = FollowerTracker(db_path, "instagram", "username", adapter)
result = tracker.poll()

print(f"Followers: {result['profile'].follower_count}")
print(f"Posts: {len(result['posts'])}")
```

## Error Handling

All API calls return objects with `ok` property:

```javascript
// Success
{ "ok": true, "data": {...} }

// Error
{ "ok": false, "error": "Error message" }
```

Handle errors in React:

```javascript
try {
  const result = await window.api.getProfile(targetId);
  if (!result.ok) {
    console.error('Error:', result.error);
  } else {
    // Use result.data
  }
} catch (err) {
  console.error('IPC error:', err);
}
```

## Rate Limiting

### Recommended Polling Intervals

- **Instagram**: 24-48 hours (session-based, no API)
- **TikTok**: 48 hours (browser-based)
- **Reddit**: 24 hours (rate-limited)
- **X/Twitter**: 72 hours (free tier)
- **Facebook**: 24-72 hours (cookie-based)
- **Threads**: 24-48 hours (session-based)
- **Snapchat**: 48+ hours (TCP scraper)

### Credit Usage

- AI Insights: 5 credits
- Sentiment Analysis: 2 credits
- Reverse Image Search: 75 credits per unique image
- Free Tools: 0 credits

## Authentication

### User Authentication

```javascript
// Sign in
const authContext = useContext(AuthContext);
authContext.login(userId, selectedTargetId);

// Sign out
authContext.logout();

// Check auth status
if (authContext.userId) {
  // User is authenticated
}
```

## Pagination

Large result sets support pagination via cursors:

```javascript
// Get first page
let result = await window.api.getComments(shortcode);

// Get next page if cursor exists
if (result.cursor) {
  result = await window.api.getComments(shortcode, result.cursor);
}
```

## Next Steps

1. Implement webhooks for real-time updates
2. Add batch operations for multiple targets
3. Export data in multiple formats (JSON, CSV, etc.)
4. Implement client-side caching with IndexedDB
5. Add streaming responses for large datasets
