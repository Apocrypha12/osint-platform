"""
Serial scheduler: polls one target at a time, with priority, backoff, and jitter.

Design:
  - target_schedule table tracks due dates, priorities, consecutive failures
  - Failures back off exponentially; successes reset the counter
  - --once mode runs due targets once and exits (Windows Task Scheduler compatible)
"""
from __future__ import annotations
import random
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from adapter import Capability
from db import connect, utcnow_iso
from tracker import FollowerTracker


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


class SerialScheduler:
    """Single-file poll queue."""

    def __init__(
        self,
        db_path: Path,
        adapter_factory,
        *,
        min_gap_seconds: float = 30.0,
        jitter_seconds: float = 600.0,
        save_media: bool = True,
    ):
        self.db_path = db_path
        self.adapter_factory = adapter_factory
        self.min_gap_seconds = min_gap_seconds
        self.jitter_seconds = jitter_seconds
        self.save_media = save_media
        self.failed = 0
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
                "INSERT OR IGNORE INTO targets (platform, username, added_at) VALUES (?, ?, ?)",
                (platform, username, utcnow_iso()),
            )
            # Then add to schedule
            conn.execute(
                """INSERT INTO target_schedule
                   (target_id, priority, interval_seconds, next_due_at, created_at)
                   SELECT id, ?, ?, ?, ?
                   FROM targets WHERE platform=? AND username=?
                   ON CONFLICT(target_id) DO UPDATE SET
                       priority=excluded.priority,
                       interval_seconds=excluded.interval_seconds""",
                (priority, int(interval_hours * 3600), _iso(_now()), utcnow_iso(), platform, username),
            )
            conn.commit()
        finally:
            conn.close()

    def _next_due(self) -> dict | None:
        """Get the next target due for polling."""
        conn = connect(self.db_path)
        try:
            row = conn.execute(
                """SELECT s.*, t.platform, t.username
                   FROM target_schedule s JOIN targets t ON t.id = s.target_id
                   WHERE s.next_due_at <= ?
                   ORDER BY s.priority DESC, s.next_due_at ASC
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

    # -- one poll ----------------------------------------------------------
    def _poll(self, row: dict) -> None:
        """Poll a single target."""
        started = _now()
        print(f"[{started.isoformat()}] polling {row['platform']}/{row['username']}")

        try:
            adapter = self.adapter_factory(row["platform"])
            tracker = FollowerTracker(self.db_path, adapter, row["platform"], row["username"], self.save_media)
            print(f"  OK: {tracker.poll_all()}")
            self._mark_success(row)
        except Exception as exc:
            print(f"  ERROR: {exc}")
            self.failed += 1
            self._mark_failure(row)

    def check_now(self, target_id: int, posts: int = 50) -> str:
        """Check one target right away and get its newest posts. Returns what happened in a sentence."""
        conn = connect(self.db_path)
        try:
            row = conn.execute(
                """SELECT s.*, t.platform, t.username, t.provider_override
                   FROM target_schedule s JOIN targets t ON t.id = s.target_id WHERE t.id = ?""",
                (target_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            raise ValueError(f"No target with id {target_id}")
        row = dict(row)
        name = row["username"]
        try:
            adapter = self.adapter_factory(row["platform"])
            tracker = FollowerTracker(self.db_path, adapter, row["platform"], name, self.save_media)
            profile = tracker.poll_profile()
        except Exception as exc:
            self._mark_failure(row)
            reason = "there is no such profile" if str(exc) == "Profile is not_found" else exc
            raise ValueError(f"{name}: {reason}") from None
        self._mark_success(row)
        followers = profile.get("followers")
        print(f"{name}: found" + (f", {followers:,} followers" if followers is not None else ""), flush=True)
        if not adapter.supports(Capability.POSTS) or adapter.paid or row["provider_override"]:
            return "Done."
        try:
            return f"Done: {tracker.poll_posts(limit=posts)['new']} post(s) saved."
        except Exception as exc:
            return f"The profile is saved, but not all posts: {exc}"

    def _mark_success(self, row: dict) -> None:
        """Update schedule after successful poll."""
        interval = timedelta(seconds=row["interval_seconds"])
        jitter = timedelta(seconds=random.uniform(0, self.jitter_seconds))
        next_due = _now() + interval + jitter

        conn = connect(self.db_path)
        try:
            conn.execute(
                """UPDATE target_schedule
                   SET next_due_at=?, consecutive_failures=0
                   WHERE target_id=?""",
                (_iso(next_due), row["target_id"]),
            )
            conn.commit()
        finally:
            conn.close()

    def _mark_failure(self, row: dict) -> None:
        """Update schedule after failed poll (exponential backoff)."""
        failures = row["consecutive_failures"] + 1
        backoff_hours = min(
            row["interval_seconds"] / 3600 * (2 ** failures),
            row["max_backoff_hours"],
        )
        next_due = _now() + timedelta(hours=backoff_hours)

        conn = connect(self.db_path)
        try:
            conn.execute(
                """UPDATE target_schedule
                   SET next_due_at=?, consecutive_failures=?
                   WHERE target_id=?""",
                (_iso(next_due), failures, row["target_id"]),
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
            # Respect min_gap_seconds before the next poll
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
            if count:
                self._stop.wait(self.min_gap_seconds)
            self._poll(row)
            count += 1
        return count

    def stop(self) -> None:
        """Stop the scheduler loop."""
        self._stop.set()
