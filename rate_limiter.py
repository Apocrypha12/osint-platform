"""Rate limiting and throttling utilities."""
from datetime import datetime, timedelta
from typing import Dict, Optional
import time


class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self, requests_per_hour: int = 100):
        self.capacity = requests_per_hour
        self.refill_rate = requests_per_hour / 3600  # Per second
        self.tokens = float(requests_per_hour)
        self.last_refill = time.time()

    def _refill(self):
        """Refill tokens based on time elapsed."""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

    def allow_request(self, tokens: int = 1) -> bool:
        """Check if request is allowed."""
        self._refill()

        if self.tokens >= tokens:
            self.tokens -= tokens
            return True

        return False

    def wait_for_token(self, tokens: int = 1):
        """Wait until token is available."""
        while not self.allow_request(tokens):
            time.sleep(0.1)

    def get_stats(self) -> dict:
        """Get current rate limit stats."""
        self._refill()
        return {
            "available_tokens": int(self.tokens),
            "capacity": self.capacity,
            "refill_rate": self.refill_rate,
            "next_available_in_seconds": max(0, (1 - self.tokens) / self.refill_rate) if self.tokens < 1 else 0
        }


class PlatformRateLimiter:
    """Per-platform rate limiters."""

    # Rate limits per platform (requests per hour)
    LIMITS = {
        "instagram": 30,      # Browser-based, conservative
        "tiktok": 60,         # Public API
        "x": 15,              # Free tier API v2
        "reddit": 30,         # Free tier
        "facebook": 20,       # Public pages only
        "threads": 20,        # Limited API access
        "snapchat": 15,       # Limited public data
    }

    def __init__(self):
        self.limiters: Dict[str, RateLimiter] = {}
        for platform, limit in self.LIMITS.items():
            self.limiters[platform] = RateLimiter(limit)

    def allow_request(self, platform: str, tokens: int = 1) -> bool:
        """Check if request allowed for platform."""
        if platform not in self.limiters:
            return True  # Unknown platform, allow

        return self.limiters[platform].allow_request(tokens)

    def wait_for_token(self, platform: str, tokens: int = 1):
        """Wait for token availability."""
        if platform in self.limiters:
            self.limiters[platform].wait_for_token(tokens)

    def get_stats(self) -> dict:
        """Get stats for all platforms."""
        return {platform: limiter.get_stats() for platform, limiter in self.limiters.items()}


class ConcurrencyLimiter:
    """Limit concurrent operations."""

    def __init__(self, max_concurrent: int = 3):
        self.max_concurrent = max_concurrent
        self.active_count = 0
        self.waiting = 0

    def acquire(self) -> bool:
        """Try to acquire a slot."""
        if self.active_count < self.max_concurrent:
            self.active_count += 1
            return True

        return False

    def release(self):
        """Release a slot."""
        if self.active_count > 0:
            self.active_count -= 1

    def get_stats(self) -> dict:
        """Get current stats."""
        return {
            "active": self.active_count,
            "max_concurrent": self.max_concurrent,
            "available_slots": self.max_concurrent - self.active_count
        }


class BackoffStrategy:
    """Exponential backoff with jitter."""

    def __init__(self, initial_delay: float = 1.0, max_delay: float = 300.0, base: float = 2.0):
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.base = base
        self.attempt = 0

    def get_delay(self) -> float:
        """Get delay for current attempt."""
        import random

        delay = min(self.initial_delay * (self.base ** self.attempt), self.max_delay)
        # Add jitter: ±25% randomness
        jitter = delay * (0.75 + 0.5 * random.random())

        return jitter

    def wait(self):
        """Wait according to backoff strategy."""
        delay = self.get_delay()
        time.sleep(delay)
        self.attempt += 1

    def reset(self):
        """Reset backoff counter."""
        self.attempt = 0

    def get_stats(self) -> dict:
        """Get current backoff stats."""
        return {
            "current_attempt": self.attempt,
            "next_delay_seconds": self.get_delay(),
            "max_delay_seconds": self.max_delay
        }


class CircuitBreaker:
    """Circuit breaker pattern for failing services."""

    def __init__(self, failure_threshold: int = 5, timeout_seconds: int = 300):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open

    def record_success(self):
        """Record a successful call."""
        self.failure_count = 0
        self.state = "closed"

    def record_failure(self):
        """Record a failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.state = "open"

    def is_available(self) -> bool:
        """Check if service is available."""
        if self.state == "closed":
            return True

        if self.state == "open":
            # Check if enough time has passed to try again
            if self.last_failure_time:
                elapsed = (datetime.now() - self.last_failure_time).total_seconds()
                if elapsed > self.timeout_seconds:
                    self.state = "half_open"
                    return True

            return False

        return True  # half_open, allow one request

    def get_stats(self) -> dict:
        """Get circuit breaker stats."""
        return {
            "state": self.state,
            "failure_count": self.failure_count,
            "failure_threshold": self.failure_threshold,
            "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "timeout_seconds": self.timeout_seconds
        }
