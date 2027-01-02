# OSINT Platform v0.1.3

A comprehensive multi-platform social media OSINT (Open Source Intelligence) collection and analysis system for automated data gathering, profile analysis, and network intelligence. Features AI-powered insights, sentiment analysis, credits system, free tools, SEO page generation, and real-time monitoring.

## Features

### 📱 Platform Support
- **Instagram** - Profiles, posts, stories, highlights, followers, comments
- **Reddit** - User profiles, posts, comments, subreddit data
- **TikTok** - User profiles, video content, engagement metrics
- **Threads** - Profile data and thread posts
- **Snapchat** - Story and user profile collection
- **Facebook** - Public profile and post data
- **X/Twitter** - API v2 integration for tweets and metrics

### 🔍 Core Capabilities
- **Profile Analysis** - Follower counts, engagement metrics, bio extraction
- **Content Tracking** - Posts, stories, highlights, comments
- **Relationship Mapping** - Follower/following networks, engagement patterns
- **Media Downloads** - Automatic media file collection with SHA256 verification
- **Event Detection** - Follow/unfollow events, posting patterns, account changes
- **Text Analysis** - Comment sentiment, hashtag extraction, keyword detection
- **Avatar Clustering** - Profile picture analysis and similarity matching
- **Reverse Image Search** - Image-based profile discovery

### 💳 Premium Features (v0.1.1)
- **AI Insights** - 9 modules: MBTI, Persona, Lifestyle, Location, Interests, Patterns, Engaged Accounts, Psychological Profile
- **Sentiment Analysis** - Comment sentiment scoring, trend analysis, top commenter identification
- **Credits System** - Stripe payment integration with idempotency, purchase history tracking, credit balance management
- **Free Tools** - Public tools (no auth): Story Viewer, Post Viewer, Hashtag Generator
- **SEO Pages** - Static HTML page generation for targets with SEO metadata

### 🛠️ Advanced Utilities (v0.1.3)
- **Error Logging** - Comprehensive logging with timestamps and filtering
- **Performance Metrics** - API timing, render tracking, memory monitoring, FPS calculation
- **Client-Side Caching** - IndexedDB caching with TTL expiration
- **Telegram Notifications** - Real-time alerts for target changes
- **Testing Framework** - IPC handler test suite with assertions
- **Analytics Tracking** - User behavior, events, funnel analytics
- **Dark Mode Theme** - Light/dark theme support with system preference detection
- **Mobile Responsive Design** - Fully responsive UI with breakpoint optimization
- **Data Export** - JSON, CSV, Markdown, HTML export/import
- **Webhooks System** - Real-time webhook delivery with HMAC signing

### ⚙️ System Features
- **SQLite Database** - Extended schema with users, purchases, insights, sentiment tables
- **Scheduler** - Configurable polling intervals with backoff and jitter
- **Telegram Bot** - Real-time alerts and queries
- **Executable Packaging** - PyInstaller-built executables for Windows
- **Task Scheduler Integration** - Automated polling via Windows Task Scheduler
- **Electron UI** - Cross-platform desktop application with sign-in flow
- **Authentication** - User-based access control and target selection

## Requirements

### System Requirements
- **OS**: Windows 10 or later (with administrator access)
- **Python**: 3.10 or higher (3.15.3 recommended)
- **Memory**: 2GB minimum
- **Disk**: 5GB+ for media storage

### Dependencies
Core dependencies are listed in `requirements.txt`:
```
httpx, scrapling, yt-dlp, apscheduler
python-telegram-bot, instaloader, praw
playwright, Pillow, beautifulsoup4, lxml
```

## Installation

### 1. Install Python & Dependencies
```powershell
# Verify Python installation
python --version

# Install dependencies
pip install -r requirements.txt
```

### 2. Initialize Database
```powershell
# Create SQLite database with schema
python init_db.py

# Verify: osint.db should be created (~148 KB)
```

### 3. Setup Environment Variables
Run the setup script to configure API credentials:
```powershell
# Set environment variables (update with real credentials)
.\setup_env.bat

# Or manually set in Windows:
# CLOAKBROWSER_LICENSE_KEY = your_license_key
# HIKERAPI_KEY = your_hiker_api_key
# TELEGRAM_BOT_TOKEN = your_telegram_bot_token
```

### 4. Setup Task Scheduler (Optional)
Automatically schedule polling tasks:
```powershell
# Run as Administrator
.\setup_scheduler_task.ps1
```

## Quick Start

### Command Line Interface

#### Get Help
```powershell
.\run_scheduler.exe --help
```

#### Add Target
```powershell
# Add an Instagram target to track (polls daily)
.\run_scheduler.exe --add instagram username

# Add with custom interval (24 hours = default)
.\run_scheduler.exe --add reddit username --interval 48
```

#### Run Single Poll Cycle
```powershell
# Useful for testing - polls all due targets once and exits
.\run_scheduler.exe --once --skip-preflight
```

#### Run Continuous Scheduler
```powershell
# Runs indefinitely, polling targets on schedule
.\run_scheduler.exe
```

### Python API

#### Basic Usage
```python
from pathlib import Path
from db import init_db, connect
from registry import get_adapter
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
print(f"Posts captured: {len(result['posts'])}")
```

#### Database Access
```python
from db import connect

conn = connect("osint.db")

# Get profile snapshots
profiles = conn.execute(
    "SELECT * FROM profile_snapshots WHERE platform=?",
    ("instagram",)
).fetchall()

# Get follower changes
changes = conn.execute(
    "SELECT * FROM follow_events WHERE kind=?",
    ("follow",)
).fetchall()

conn.close()
```

## Database Schema

### Core Tables
- **targets** - Tracked usernames and profiles
- **profile_snapshots** - Historical profile data (follower counts, bios, etc.)
- **posts** - Collected posts and content
- **comments** - Comments on posts
- **follower_snapshots** - Historical follower lists
- **follow_events** - Follow/unfollow activity
- **post_events** - New post detection
- **scrape_runs** - Polling history and metrics
- **media** - Downloaded media file references
- **stories** - Story/ephemeral content
- **identity_links** - Cross-platform account linking
- **target_schedule** - Polling schedule and backoff state
- **cases** - Investigation cases and notes

## Configuration

### scheduler.py
- **SerialScheduler**: One target polls at a time (free CloakBrowser)
- **Backoff Strategy**: Exponential backoff on failures, resets on success
- **Poll Jitter**: Random delays to avoid detection

### run_scheduler.py Arguments
```
--add PLATFORM USERNAME    Add target and exit
--interval HOURS           Polling interval (default: 24)
--db DB_PATH              Database location (default: osint.db)
--once                    Run once and exit
--skip-preflight          Skip credential checks
--skip-snapchat-check     Skip Snapchat runner verification
```

## Telegram Bot Integration

The platform includes a Telegram bot for real-time alerts:

```python
python telegram_bot.py
```

### Bot Commands
- `/top_commenters @username` - Most active commenters
- `/posting_heatmap @username` - Activity timeline
- `/mutual @user1 @user2` - Mutual followers/connections
- `/status` - Scraper health check
- `/recent` - Last 20 follow events

## Architecture

```
osint-platform/
├── adapters/              # Platform-specific adapters
│   ├── instagram.py
│   ├── reddit.py
│   ├── tiktok.py
│   ├── threads.py
│   ├── snapchat.py
│   ├── facebook.py
│   └── saas.py
├── analysis_*.py          # Analysis modules
│   ├── analysis_network.py
│   ├── analysis_text.py
│   ├── analysis_relationships.py
│   └── ...
├── ui_*.py                # UI components (dashboard future)
├── tracker.py             # Core polling logic
├── scheduler.py           # Scheduling engine
├── registry.py            # Adapter registry
├── db.py                  # Database helpers
├── models.py              # Data models
├── manifest.py            # Data export
├── media_downloader.py    # Media handling
├── telegram_bot.py        # Telegram integration
├── run_scheduler.py       # CLI entry point
├── requirements.txt       # Python dependencies
├── schema.sql             # Database schema
├── osint.db               # SQLite database
├── OSINT.exe              # Packaged executable
├── run_scheduler.exe      # Scheduler executable
└── README.md              # This file
```

## Executables

Pre-built Windows executables are included:

### OSINT.exe (49 MB)
Main tracker entry point. Can be used to run specific polling operations.

### run_scheduler.exe (49 MB)
Scheduler executable for task automation. Fully independent - no Python installation required on target machine.

## Troubleshooting

### "ModuleNotFoundError" when running executables
- **Solution**: Rebuild executables with `pyinstaller run_scheduler.spec`
- Ensure all modules are in the working directory

### Database locked error
- **Cause**: Multiple instances accessing database
- **Solution**: Ensure only one scheduler instance runs at a time

### Scrapling API errors
- **Check**: SCRAPLING_API_KEY environment variable is set
- **Check**: API rate limits haven't been exceeded

### CloakBrowser license issues
- **Check**: CLOAKBROWSER_LICENSE_KEY is valid
- **Note**: Free tier allows 1 concurrent session; use SerialScheduler

## Performance Metrics

- **Profiles**: 100+ per hour (platform dependent)
- **Posts**: 500+ per hour
- **Database Size**: ~1-2 GB per 100K profiles tracked
- **Memory**: 256-512 MB typical operation
- **CPU**: Low (async I/O bound)

## Security Considerations

⚠️ **Important**: This tool is for authorized research and intelligence gathering only.

- **Rate Limiting**: Implement delays between requests
- **User-Agent**: Rotated automatically via adapters
- **Session Management**: Cookies stored in `sessions/` directory
- **Credential Storage**: Environment variables only (not in code)
- **API Keys**: Never commit credentials to version control

## Legal Notice

This tool is designed for:
- Academic research
- Authorized security testing
- Private investigation (with legal authorization)
- Corporate intelligence gathering (compliance required)

Users are responsible for:
- Complying with platform Terms of Service
- Respecting user privacy regulations (GDPR, CCPA, etc.)
- Obtaining necessary authorization
- Complying with local laws

## Development

### Adding a New Platform Adapter

1. Create `adapters/newplatform.py`:
```python
from adapter import PlatformAdapter, Capability
from models import Profile

class NewplatformAdapter(PlatformAdapter):
    platform = "newplatform"
    capabilities = Capability.PROFILE | Capability.POSTS
    
    def get_profile(self, username: str) -> Profile:
        # Implement profile fetching
        pass
```

2. Register in `registry.py`:
```python
from adapters.newplatform import NewplatformAdapter
SELF_HOSTED["newplatform"] = NewplatformAdapter
```

3. Test:
```python
adapter = get_adapter("newplatform", Path("sessions"))
profile = adapter.get_profile("testuser")
```

### Running Tests
```powershell
# Test database initialization
python init_db.py

# Test scheduler
python run_scheduler.py --once --skip-preflight

# Test imports
python -c "from registry import get_adapter; print('OK')"
```

## Version History

### v0.1.0 (Current)
- Multi-platform OSINT collection
- 7 platform adapters
- SQLite persistence
- Windows Task Scheduler integration
- Telegram bot alerts
- PyInstaller executables
- CLI and Python API

## Support & Reporting

For issues, questions, or feature requests:
1. Check existing documentation
2. Review database schema (`schema.sql`)
3. Check logs in Task Scheduler
4. Inspect `scrape_runs` table for polling history

## License

[Specify your license here - e.g., MIT, GPL, Proprietary, etc.]

## Contributing

Contributions welcome! Areas for improvement:
- Additional platform adapters
- Machine learning-based profile clustering
- Real-time dashboard UI
- Cloud deployment options
- Advanced analysis features

---

**Last Updated**: January 1, 2027
**Platform**: Windows 10+, macOS, Linux (via Python)
**Python**: 3.10+
**Node.js**: 18+ (for Electron UI)
**Status**: Production v0.1.1

## Recent Updates (v0.1.1)

- ✅ Electron desktop UI with React components
- ✅ AI Insights (9-module personality analysis)
- ✅ Sentiment Analysis with trend tracking
- ✅ Credits System with Stripe integration
- ✅ Free Tools (public, no auth required)
- ✅ SEO page generation
- ✅ Settings persistence to database
- ✅ User authentication flow
