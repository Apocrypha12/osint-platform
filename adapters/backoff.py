"""Backoff strategy for restricted and rate-limited targets."""
from datetime import datetime, timedelta


RESTRICTED_INTERVAL_HOURS = 168   # weekly — restricted targets are the loudest signal
RATE_LIMITED_BACKOFF_MINUTES = 60


def next_poll_at(status: str, now: datetime, base_interval_seconds: int) -> datetime:
    """Compute the next poll time based on target status."""
    if status == "restricted":
        return now + timedelta(hours=RESTRICTED_INTERVAL_HOURS)
    if status == "rate_limited":
        return now + timedelta(minutes=RATE_LIMITED_BACKOFF_MINUTES)
    return now + timedelta(seconds=base_interval_seconds)
