# Dynamic Interval Recomputation

## Overview

Intervals can be:
- **Auto**: Recomputed on each successful poll based on current auth state
- **Pinned**: User-set interval stays fixed regardless of auth changes

## Schema

```sql
ALTER TABLE target_schedule ADD COLUMN interval_auto INTEGER NOT NULL DEFAULT 1;
```

- `1` = auto (recomputed each poll)
- `0` = user-pinned (stays fixed)

## Implementation

### 1. Effective-interval helper

```python
def _effective_interval(self, platform: str,
                        authenticated: bool | None = None) -> float:
    """Compute interval for platform + auth state."""
    spec = PLATFORM_INTERVALS.get(platform)
    if spec is None:
        return self.default_interval_hours
    if authenticated is None:
        authenticated = _default_auth(platform)
    return spec["authenticated"] if authenticated else spec["anonymous"]
```

### 2. Add_target records auto flag

```python
def add_target(self, platform: str, username: str, *,
               priority: int = 0,
               interval_hours: float | None = None,
               authenticated: bool | None = None) -> None:
    """Add target with auto/pinned interval flag."""
    auto = 1 if interval_hours is None else 0
    if interval_hours is None:
        interval_hours = self._effective_interval(platform, authenticated)

    conn = connect(self.db_path)
    try:
        conn.execute(
            """INSERT INTO target_schedule
                   (target_id, platform, username, priority, interval_hours,
                    interval_auto, next_due_at)
               SELECT id, ?, ?, ?, ?, ?, ?
               FROM targets WHERE platform=? AND username=?
               ON CONFLICT(target_id) DO UPDATE SET
                   priority=excluded.priority,
                   interval_hours=excluded.interval_hours,
                   interval_auto=excluded.interval_auto""",
            (platform, username, priority, interval_hours, auto,
             _iso(_now()), platform, username),
        )
    finally:
        conn.close()
```

| Call | auto flag | interval_hours | behavior |
|------|-----------|-----------------|----------|
| `add_target("facebook", "x")` | 1 | 72h or 24h (auth-based) | Re-evaluate each poll |
| `add_target("facebook", "x", interval_hours=12)` | 0 | 12h | Stay 12h forever |
| `add_target("facebook", "x", authenticated=True)` | 1 | 24h | Re-evaluate each poll |

### 3. Mark_success recomputes when auto

```python
def _mark_success(self, row: dict, result: dict, started: datetime) -> None:
    """On successful poll, recompute interval if auto, else use stored."""
    if row["interval_auto"]:
        interval_hours = self._effective_interval(row["platform"])
    else:
        interval_hours = row["interval_hours"]

    jitter = timedelta(seconds=random.uniform(0, self.jitter_seconds))
    next_due = _now() + timedelta(hours=interval_hours) + jitter

    conn = connect(self.db_path)
    try:
        conn.execute(
            """UPDATE target_schedule
               SET next_due_at=?, last_polled_at=?, consecutive_failures=0,
                   interval_hours=?
               WHERE target_id=?""",
            (_iso(next_due), _iso(started), interval_hours, row["target_id"]),
        )
    finally:
        conn.close()
```

### 4. Mark_failure unchanged

`_mark_failure` doesn't touch `interval_hours`. It only sets `next_due_at` from backoff:

```python
def _mark_failure(self, row: dict, error: str) -> None:
    """On failure, apply backoff without changing interval."""
    next_due = _now() + timedelta(hours=self._backoff_hours(row))
    conn = connect(self.db_path)
    try:
        conn.execute(
            """UPDATE target_schedule
               SET next_due_at=?, consecutive_failures=consecutive_failures+1,
                   last_error=?
               WHERE target_id=?""",
            (_iso(next_due), error, row["target_id"]),
        )
    finally:
        conn.close()
```

## Behavior

### Scenario 1: Facebook anonymous → authenticated

```python
sched.add_target("facebook", "page")  # auto=1, interval=72h (FB_COOKIES_FILE unset)
# Poll 1: runs at 72h cadence (anonymous)

export FB_COOKIES_FILE=/path/to/cookies.json
# Poll 2: re-evaluates on success → interval=24h (authenticated)
# Future polls run at 24h
```

### Scenario 2: User pins interval

```python
sched.add_target("facebook", "page", interval_hours=12)  # auto=0, interval=12h
# Polls run at 12h regardless of auth state changes
```

### Scenario 3: Failure doesn't change interval

```python
sched.add_target("facebook", "page")  # auto=1, interval=72h
# Poll 1: fails
# Poll 2: backoff applies (next_due delayed), but interval stays 72h
# Poll 2 succeeds: interval re-evaluated (may change if auth state changed)
```

## Migration

Existing rows default to `interval_auto=1`. A Facebook target added before this change will start re-evaluating its interval on the next successful poll.

## Notes

- **User-pin wins**: `interval_hours=12` sets `auto=0`, so it stays 12h forever
- **Auth re-read every poll**: `_default_auth()` checks `FB_COOKIES_FILE` on every call
- **Takes effect after poll**: New interval governs next poll, not current one
- **Backoff unaffected**: Failure still backs off; backoff is on top of interval
