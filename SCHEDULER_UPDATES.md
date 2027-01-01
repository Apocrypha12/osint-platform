# Scheduler Updates for Platform-Specific Intervals

## Changes to scheduler.py

### 1. Import platform intervals
```python
from scheduler_intervals import PLATFORM_INTERVALS
```

### 2. Update add_target method
```python
from scheduler_intervals import PLATFORM_INTERVALS, _default_auth

def add_target(self, platform: str, username: str, *,
               priority: int = 0,
               interval_hours: float | None = None,
               authenticated: bool | None = None) -> None:
    """Add or update a target for monitoring.
    
    Args:
        platform: social media platform (instagram, tiktok, facebook, etc)
        username: target username
        priority: scheduling priority (lower = earlier)
        interval_hours: polling interval in hours (explicit override)
                       If None, resolved from platform spec or scheduler default
        authenticated: auth state for Facebook interval selection
                      If None, checks FB_COOKIES_FILE environment variable
    """
    # Resolve interval: explicit → platform spec → scheduler default
    if interval_hours is None:
        spec = PLATFORM_INTERVALS.get(platform)
        if spec is None:
            # No platform spec, use scheduler default
            interval_hours = self.default_interval_hours
        elif isinstance(spec, dict):
            # Platform has auth-dependent intervals (Facebook)
            if authenticated is None:
                authenticated = _default_auth(platform)
            interval_hours = spec["authenticated" if authenticated else "anonymous"]
        else:
            # Platform has fixed interval
            interval_hours = spec
    
    conn = connect(self.db_path)
    try:
        conn.execute(
            """INSERT INTO targets (platform, username, added_at)
               VALUES (?, ?, datetime('now'))
               ON CONFLICT(platform, username) DO NOTHING""",
            (platform, username),
        )
        
        conn.execute(
            """INSERT INTO target_schedule
                   (target_id, platform, username, priority, 
                    interval_hours, next_due_at)
               SELECT id, ?, ?, ?, ?, ?
               FROM targets 
               WHERE platform = ? AND username = ?
               ON CONFLICT(target_id) DO UPDATE SET
                   priority = excluded.priority,
                   interval_hours = excluded.interval_hours,
                   next_due_at = excluded.next_due_at""",
            (platform, username, priority, interval_hours,
             _iso(_now()), platform, username),
        )
        conn.commit()
    finally:
        conn.close()
```

## Migration: Update existing Facebook targets

If you already have Facebook targets with 24h interval, update them to 72h:

```sql
UPDATE target_schedule
SET interval_hours = 72.0
WHERE platform = 'facebook' AND interval_hours = 24.0;
```

## Usage Examples

```python
# Explicit: you know the auth state
sched.add_target("facebook", "page1", authenticated=True)   # 24h (with cookies)
sched.add_target("facebook", "page2", authenticated=False)  # 72h (anonymous)

# Implicit: reads FB_COOKIES_FILE env var at add time
sched.add_target("facebook", "page3")
# → 24h if FB_COOKIES_FILE set, else 72h

# Override interval (ignores auth spec and platform default)
sched.add_target("facebook", "page4", interval_hours=12)

# Other platforms (always authenticated)
sched.add_target("instagram", "example", interval_hours=12)
```

## Notes

- **Explicit interval wins**: `interval_hours` parameter overrides platform spec and auth check
- **Implicit auth**: If `authenticated` not given, checks `_default_auth()` which reads `FB_COOKIES_FILE`
- **Snapshot at add time**: Auth state is captured when target added; changing `FB_COOKIES_FILE` doesn't adjust existing targets (re-run `add_target` or `UPDATE target_schedule`)
- **Platform-specific**: Only Facebook has anonymous/authenticated split; other platforms use `True` (authenticated)
- **Rate limit adjustment**: 72h is conservative for anonymous; with cookies use 24h or lower
- **Backoff cap**: If interval > 72h, raise `max_backoff_hours` too or backoff will cap lower than normal cadence
