"""
Serial scheduler: one browser session at a time.

The CloakBrowser free key allows exactly 1 concurrent session.
This scheduler implements a strict FIFO queue with priority, backoff, and jitter.

Design:
  - One target polls at a time, browser opened and closed per poll
  - target_schedule table tracks due dates, priorities, consecutive failures
  - Failures back off exponentially; successes reset the counter
  - --once mode runs due targets once and exits (Windows Task Scheduler compatible)

If you upgrade to CloakBrowser Pro (multiple sessions), the only change is
swapping SerialScheduler for a PoolScheduler — all the scheduling logic stays.
"""
from __future__ import annotations
import random
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from db import connect, utcnow_iso
from tracker import FollowerTracker
from scrapling_client import ScraplingClient
from cloak_cdp import cloak_cdp_sync


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


class SerialScheduler:
    """
    Single-file poll queue.

    One browser session at a time. The browser is opened for one target's poll
    and closed before the next target starts.
    """

    def __init__(
        self,
        db_path: Path,
        adapter_factory,
        *,
        cdp_port: int = 9242,
        use_cloak: bool = True,
        min_gap_seconds: float = 30.0,
        max_backoff_hours: float = 72.0,
        jitter_seconds: float = 600.0,
        launch_kwargs: dict | None = None,
    ):
        self.db_path = db_path
        self.adapter_factory = adapter_factory
        self.cdp_port = cdp_port
        self.use_cloak = use_cloak
        self.min_gap_seconds = min_gap_seconds
        self.max_backoff_hours = max_backoff_hours
        self.jitter_seconds = jitter_seconds
        self.launch_kwargs = launch_kwargs or {}
        self._stop = threading.Event()

    # -- queue management --------------------------------------------------
    def add_target(
        self, platform: str, username: str, *, priority: int = 0, interval_hours: float = 24.0
    ) -> None:
        """Register a target for polling."""
        conn = connect(self.db_path)
        try:
            # First ensure the target exists
            conn.execute(
                "INSERT OR IGNORE INTO targets (platform, user_id, username, added_at) "
                "VALUES (?, ?, ?, ?)",
                (platform, username, username, utcnow_iso()),
            )
            # Then add to schedule
            conn.execute(
                """INSERT INTO target_schedule
                   (target_id, platform, username, priority, interval_hours, next_due_at)
                   SELECT id, ?, ?, ?, ?, ?
                   FROM targets WHERE platform=? AND username=?
                   ON CONFLICT(target_id) DO UPDATE SET
                       priority=excluded.priority,
                       interval_hours=excluded.interval_hours""",
                (platform, username, priority, interval_hours, _iso(_now()), platform, username),
            )
            conn.commit()
        finally:
            conn.close()

    def _next_due(self) -> dict | None:
        """Get the next target due for polling."""
        conn = connect(self.db_path)
        try:
            row = conn.execute(
                """SELECT * FROM target_schedule
                   WHERE next_due_at <= ?
                   ORDER BY priority DESC, next_due_at ASC
                   LIMIT 1""",
                (utcnow_iso(),),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def _seconds_until_next(self) -> float:
        """How long until the next target is due."""
        conn = connect(self.db_path)
        try:
            row = conn.execute("SELECT MIN(next_due_at) AS nxt FROM target_schedule").fetchone()
            if not row or not row["nxt"]:
                return 60.0
            nxt = datetime.fromisoformat(row["nxt"])
            delta = (nxt - _now()).total_seconds()
            return max(1.0, delta)
        finally:
            conn.close()

    # -- session -----------------------------------------------------------
    @contextmanager
    def _session(self):
        """Open the browser session (CloakBrowser or plain Scrapling)."""
        if self.use_cloak:
            with cloak_cdp_sync(self.cdp_port, **self.launch_kwargs) as cdp:
                with ScraplingClient(cdp_url=cdp) as client:
                    yield client
        else:
            with ScraplingClient() as client:
                yield client

    # -- one poll ----------------------------------------------------------
    def _poll(self, row: dict) -> None:
        """Poll a single target."""
        started = _now()
        print(f"[{started.isoformat()}] polling {row['platform']}/{row['username']}")

        try:
            with self._session() as client:
                adapter = self.adapter_factory(row["platform"], client)
                tracker = FollowerTracker(
                    self.db_path, adapter, row["platform"], row["username"]
                )
                result = tracker.poll_all()
                print(f"  → {result}")

            self._mark_success(row, result, started)

        except Exception as exc:
            print(f"  ERROR: {exc}")
            self._mark_failure(row, exc, started)

    def _mark_success(self, row: dict, result: dict, started: datetime) -> None:
        """Update schedule after successful poll."""
        interval = timedelta(hours=row["interval_hours"])
        jitter = timedelta(seconds=random.uniform(0, self.jitter_seconds))
        next_due = _now() + interval + jitter

        conn = connect(self.db_path)
        try:
            conn.execute(
                """UPDATE target_schedule
                   SET next_due_at=?, last_polled_at=?, consecutive_failures=0
                   WHERE target_id=?""",
                (_iso(next_due), _iso(started), row["target_id"]),
            )
            conn.commit()
        finally:
            conn.close()

    def _mark_failure(self, row: dict, exc: Exception, started: datetime) -> None:
        """Update schedule after failed poll (exponential backoff)."""
        failures = row["consecutive_failures"] + 1
        backoff_hours = min(
            row["interval_hours"] * (2 ** failures),
            self.max_backoff_hours,
        )
        next_due = _now() + timedelta(hours=backoff_hours)

        conn = connect(self.db_path)
        try:
            conn.execute(
                """UPDATE target_schedule
                   SET next_due_at=?, last_polled_at=?, consecutive_failures=?
                   WHERE target_id=?""",
                (_iso(next_due), _iso(started), failures, row["target_id"]),
            )
            conn.commit()
        finally:
            conn.close()

    # -- main loop ---------------------------------------------------------
    def run(self) -> None:
        """Run the scheduler forever."""
        print("Scheduler started (press Ctrl+C to stop)")
        while not self._stop.is_set():
            row = self._next_due()
            if row is None:
                wait_secs = min(self._seconds_until_next(), 60.0)
                self._stop.wait(wait_secs)
                continue

            self._poll(row)
            # Respect min_gap_seconds before opening the next session
            self._stop.wait(self.min_gap_seconds)

    def run_once(self) -> int:
        """
        Poll every currently-due target once, then return.

        For Windows Task Scheduler: run every 15 minutes, it drains due targets and exits.
        """
        count = 0
        while True:
            row = self._next_due()
            if row is None:
                break
            self._poll(row)
            count += 1
            self._stop.wait(self.min_gap_seconds)
        return count

    def stop(self) -> None:
        """Stop the scheduler loop."""
        self._stop.set()
