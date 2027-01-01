# Reddit Integration Setup

Reddit is the sixth platform, using the official PRAW API — clean, no browser capture, generous rate limits.

## 1. Create Reddit OAuth App

1. Go to https://www.reddit.com/prefs/apps
2. Click "Create an app" or "Create another app"
3. Fill in:
   - **name**: "OSINT Scraper" (or your app name)
   - **app type**: "Script" (not web app, not installed app)
   - **description**: "Social media OSINT scraper"
   - **about url**: Leave blank or your project URL
   - **redirect uri**: http://localhost:8080 (script apps don't use this, but required field)
4. Click "Create app"
5. You'll see a box with:
   - **client_id** (under the app name, 14 chars)
   - **client_secret** (the long string)

## 2. Set Environment Variables

```bash
export REDDIT_CLIENT_ID="your_14_char_id"
export REDDIT_CLIENT_SECRET="your_secret_string"
export REDDIT_USER_AGENT="windows:osint-tool:v1.0 (by /u/yourusername)"
```

**User agent format:** `platform:app:version (by /u/yourname)` or `contact@example.com`
- Required by Reddit API
- Should be unique and descriptive
- Include your Reddit username or email for contact

**Windows PowerShell:**
```powershell
$env:REDDIT_CLIENT_ID = "your_14_char_id"
$env:REDDIT_CLIENT_SECRET = "your_secret_string"
$env:REDDIT_USER_AGENT = "windows:osint-tool:v1.0 (by /u/yourusername)"
```

**Permanent (Windows):**
```powershell
[Environment]::SetEnvironmentVariable("REDDIT_CLIENT_ID", "your_id", "User")
[Environment]::SetEnvironmentVariable("REDDIT_CLIENT_SECRET", "your_secret", "User")
[Environment]::SetEnvironmentVariable("REDDIT_USER_AGENT", "windows:osint-tool:v1.0 (by /u/yourusername)", "User")
```

## 3. Add Reddit Target

```bash
python run_scheduler.py --add reddit username
# or with custom interval (hours)
python run_scheduler.py --add reddit username --interval 48
```

## 4. Run Scheduler

```bash
export REDDIT_CLIENT_ID="..."
export REDDIT_CLIENT_SECRET="..."
python run_scheduler.py
```

## What Gets Scraped

| Data | Available | Notes |
|------|-----------|-------|
| Profile | ✅ | username, karma, subreddit |
| Posts | ✅ | title, score, comments, timestamp |
| Comments | ✅ | text, score, author, timestamp |
| Followers | ❌ | Reddit API doesn't expose |
| Stories | ❌ | Reddit doesn't have stories |
| DMs | ❌ | API doesn't expose |

## Rate Limits

- **Requests:** 60/minute (Reddit's OAuth limit)
- **Scheduler gap:** 30s between requests (uses ~2/minute, well under limit)
- **Default interval:** 24 hours (scheduler default)
- **No backoff needed:** PRAW handles limits gracefully

## Features

| Feature | Availability |
|---------|--------------|
| Profile scraping | ✅ |
| Post scraping | ✅ |
| Comment scraping | ✅ |
| Text analysis | ✅ (word frequencies, wordclouds) |
| Real-time streaming | ✅ (separate process via `reddit_streamer.py`) |
| Dynamic intervals | ✅ (see Phase 4 scheduler docs) |

## Real-Time Streaming

Stream new comments/submissions in real-time (only platform that supports it):

```python
from reddit_streamer import RedditStreamer
from pathlib import Path

streamer = RedditStreamer(
    Path("osint.db"),
    client_id=os.environ["REDDIT_CLIENT_ID"],
    client_secret=os.environ["REDDIT_CLIENT_SECRET"],
    user_agent=os.environ["REDDIT_USER_AGENT"],
)

# Stream from one redditor (blocks forever)
streamer.stream_target_submissions("username")

# Or stream subreddit, filter to targets
# streamer.stream_subreddit_comments("subreddit", ["user1", "user2"])
```

Run in a separate process:
```bash
python -c "
from reddit_streamer import RedditStreamer
import os
from pathlib import Path

streamer = RedditStreamer(
    Path('osint.db'),
    os.environ['REDDIT_CLIENT_ID'],
    os.environ['REDDIT_CLIENT_SECRET'],
    os.environ['REDDIT_USER_AGENT'],
)
streamer.stream_target_submissions('username')
"
```

## Text Analysis

After scraping, analyze target's corpus:

```python
from analysis.text import (
    analyze_word_frequencies,
    detect_interests,
    generate_wordcloud,
    linguistic_profile,
)

# Top words
words = analyze_word_frequencies(db_path, target_id, top_n=50)

# Inferred interests
interests = detect_interests(db_path, target_id)

# Generate wordcloud image
generate_wordcloud(db_path, target_id, Path("wordcloud.png"))

# Linguistic profile (vocabulary richness, etc)
profile = linguistic_profile(db_path, target_id)
```

## Troubleshooting

| Error | Fix |
|-------|-----|
| `InvalidAuth` | Check client_id/secret are correct; regenerate app if needed |
| `ResponseException` | Temporary Reddit API issue; scheduler will retry |
| `Rate limit exceeded` | Shouldn't happen; increase `min_gap_seconds` in scheduler if it does |
| `prawcore.exceptions.RequestException` | Network issue; scheduler retries with backoff |

## Security Notes

- Never commit client_id/secret to version control
- Use environment variables or `.env` file
- Regenerate credentials if compromised
- Reddit tracks all API usage; use a descriptive user agent for accountability

## Next Steps

1. Create Reddit OAuth app (above)
2. Set environment variables
3. Run scheduler: `python run_scheduler.py`
4. Add targets: `python run_scheduler.py --add reddit username`
5. Optional: Set up livestream in separate process
