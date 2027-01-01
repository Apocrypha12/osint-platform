# Preflight Validation System

Preflight runs before the scheduler loop and checks:
1. **Required credentials** — fail startup if missing (exit code 1)
2. **Optional credentials** — warn but continue if missing
3. **File paths** — verify config files exist
4. **Process dependencies** — check if required services are running

## Quick Reference

```bash
# Run with preflight (default)
python run_scheduler.py

# Skip all checks
python run_scheduler.py --skip-preflight

# Skip Snapchat scraper check (faster startup)
python run_scheduler.py --skip-snapchat-check

# One poll cycle with checks
python run_scheduler.py --once
```

## Credential Requirements

### Required Credentials

| Platform | Variables | Reason | Missing → |
|----------|-----------|--------|-----------|
| Reddit | `REDDIT_CLIENT_ID`<br/>`REDDIT_CLIENT_SECRET` | PRAW auth | ❌ Exit 1 (no fallback) |

### Optional Credentials

| Platform | Variables | Default Behavior | Missing → |
|----------|-----------|------------------|-----------|
| Facebook | `FB_COOKIES_FILE` | Anonymous mode | ⚠️ Warn, followers won't work |

## Dependency Checks

### Snapchat Scraper

If any target is on Snapchat, preflight checks if the scraper is listening:

```python
socket.create_connection(("localhost", 8000), timeout=3)
```

**Result:**
- ✅ Connected — Scraper listening, safe to start
- ❌ Connection refused / timeout — Scraper not running, exit 1

**How to run Snapchat scraper:**
```bash
docker run -p 8000:8000 snapchat-scraper
# or
python snapchat_scraper.py --port 8000
```

**Configure scraper location:**
```bash
export SNAPCHAT_SCRAPER_URL="http://192.168.1.100:8000"  # Remote host
python run_scheduler.py  # Uses configured URL
```

**Skip check:**
```bash
python run_scheduler.py --skip-snapchat-check
```

**Why TCP connect?**
- Single syscall, no HTTP layer
- Doesn't depend on specific endpoints (/health, etc)
- Fast on localhost (instant if listening, ~3s if dead)
- Answers the real question: "is the process listening?"

## Workflow

### Platform-Specific

1. **Query `target_schedule`** — Get list of platforms being polled
2. **Check required credentials** — REDDIT_CLIENT_ID, etc.
3. **Warn on optional credentials** — FB_COOKIES_FILE
4. **Verify file paths** — FB_COOKIES_FILE file exists
5. **Check dependencies** — Snapchat scraper up?

### Example: Instagram-only setup
```bash
python run_scheduler.py --add instagram username
python run_scheduler.py  # No checks needed (Instagram is built-in)
```

### Example: Reddit setup
```bash
python run_scheduler.py --add reddit username
export REDDIT_CLIENT_ID="..."
export REDDIT_CLIENT_SECRET="..."
python run_scheduler.py  # ✅ Passes preflight
```

### Example: Snapchat setup (with scraper)
```bash
python run_scheduler.py --add snapchat username
# In another terminal
docker run -p 8000:8000 snapchat-scraper
# Back here
python run_scheduler.py  # ✅ Checks scraper is running
```

## Error Messages

| Error | Cause | Fix |
|-------|-------|-----|
| `reddit: REDDIT_CLIENT_ID is not set` | Missing env var | `export REDDIT_CLIENT_ID=...` |
| `reddit: REDDIT_CLIENT_SECRET is not set` | Missing env var | `export REDDIT_CLIENT_SECRET=...` |
| `facebook: FB_COOKIES_FILE points to missing file: /path/to/cookies.json` | File deleted or path wrong | Check file exists or update env var |
| `snapchat: scraper not running` | Snapchat service down | Start scraper or use `--skip-snapchat-check` |

## Warnings (Non-Fatal)

| Warning | Meaning | Continues? |
|---------|---------|-----------|
| `facebook: FB_COOKIES_FILE not set — running in anonymous mode` | No cookies file → limited followers access | ✅ Yes |

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All checks passed, scheduler running |
| 1 | Preflight failed (missing required credential or dependency) |
| 2 | Argument error (bad CLI flags) |

## Bypass

### Skip All Checks

```bash
python run_scheduler.py --skip-preflight
```

**Use when:**
- Testing without all credentials set up
- Running in CI/CD with mocked adapters
- Debugging scheduler logic
- Running `--add` (target creation doesn't need credentials)

### Skip Snapchat Check

```bash
python run_scheduler.py --skip-snapchat-check
```

**Use when:**
- Snapchat scraper is running elsewhere (different port, different machine)
- You'll start the scraper manually
- You're not using Snapchat targets yet

### Combining Flags

```bash
python run_scheduler.py --skip-preflight --once
python run_scheduler.py --skip-snapchat-check --db backup.db
```

## Implementation Details

### Only Checks Active Platforms

Preflight **only** validates platforms with rows in `target_schedule`:
- You can run Instagram-only without setting Reddit credentials
- Adding Reddit later requires setting REDDIT_* env vars before next run
- Snapchat check only runs if Snapchat targets exist

### File Existence Check

`FB_COOKIES_FILE` is verified to exist at startup:
```python
if path and not Path(path).exists():
    errors.append(f"facebook: FB_COOKIES_FILE points to missing file: {path}")
```

**Catches:**
- Cookies file was deleted
- Path is incorrect
- Export format changed

### No Network Timeouts (Except Snapchat)

Preflight doesn't ping Reddit, Instagram, or other API hosts:
- Avoids startup latency (~1-2s per ping)
- Those services are checked at poll time with backoff
- Snapchat scraper is local, so check is fast

## Advanced: Custom Preflight

To extend preflight for additional platforms or checks:

```python
# preflight.py
REQUIRED = {
    "reddit": ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"],
    "custom": ["CUSTOM_API_KEY"],  # Add your platform
}

OPTIONAL = {
    "facebook": ["FB_COOKIES_FILE"],
    "custom": ["CUSTOM_WEBHOOK_URL"],  # Optional for custom
}
```

Then in `adapter_factory()`:
```python
elif platform == "custom":
    cfg.update(api_key=os.environ.get("CUSTOM_API_KEY"))
```

## See Also

- [Scheduler intervals](SCHEDULER_UPDATES.md) — Polling frequency per platform
- [Reddit setup](REDDIT_SETUP.md) — Credentials for Reddit
- [Facebook integration](FACEBOOK_SETUP.md) — Cookies file setup
