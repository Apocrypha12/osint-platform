"""Batch operations for target management and data export."""
from typing import List, Iterator, Optional
from pathlib import Path
from datetime import datetime


class BatchOperations:
    """Batch operations on targets and data."""

    def __init__(self, db_path: Path = Path("osint.db")):
        from db import connect
        self.db_path = db_path
        self.connect = connect

    def add_targets_batch(self, targets: List[dict]) -> dict:
        """Add multiple targets at once."""
        from validation import TargetValidator, ValidationError

        results = {"added": [], "failed": [], "skipped": []}
        conn = self.connect(str(self.db_path))

        try:
            for i, target in enumerate(targets):
                try:
                    validated = TargetValidator.validate_add_target(
                        target.get("platform"),
                        target.get("username"),
                        target.get("interval")
                    )

                    # Check if already exists
                    existing = conn.execute(
                        "SELECT id FROM targets WHERE platform=? AND username=?",
                        [validated["platform"], validated["username"]]
                    ).fetchone()

                    if existing:
                        results["skipped"].append({
                            "index": i,
                            "reason": "Target already exists",
                            "target": validated
                        })
                        continue

                    # Add target
                    now = datetime.now().isoformat()
                    conn.execute(
                        "INSERT INTO targets (platform, username, added_at) VALUES (?, ?, ?)",
                        [validated["platform"], validated["username"], now]
                    )

                    target_id = conn.lastrowid

                    # Add to schedule
                    conn.execute(
                        "INSERT INTO target_schedule (target_id, interval_seconds, created_at) VALUES (?, ?, ?)",
                        [target_id, int(validated["interval"] * 3600), now]
                    )

                    results["added"].append({
                        "index": i,
                        "target_id": target_id,
                        "target": validated
                    })

                except ValidationError as e:
                    results["failed"].append({
                        "index": i,
                        "error": str(e),
                        "target": target
                    })
                except Exception as e:
                    results["failed"].append({
                        "index": i,
                        "error": f"Database error: {str(e)}",
                        "target": target
                    })

            conn.commit()

        finally:
            conn.close()

        return results

    def delete_targets_batch(self, target_ids: List[int]) -> dict:
        """Delete multiple targets."""
        results = {"deleted": [], "failed": []}
        conn = self.connect(str(self.db_path))

        try:
            for target_id in target_ids:
                try:
                    if not isinstance(target_id, int) or target_id <= 0:
                        raise ValueError("Invalid target_id")

                    # Check if exists
                    existing = conn.execute(
                        "SELECT platform, username FROM targets WHERE id=?",
                        [target_id]
                    ).fetchone()

                    if not existing:
                        results["failed"].append({
                            "target_id": target_id,
                            "error": "Target not found"
                        })
                        continue

                    # Delete
                    conn.execute("DELETE FROM targets WHERE id=?", [target_id])

                    results["deleted"].append({
                        "target_id": target_id,
                        "target": {
                            "platform": existing[0],
                            "username": existing[1]
                        }
                    })

                except Exception as e:
                    results["failed"].append({
                        "target_id": target_id,
                        "error": str(e)
                    })

            conn.commit()

        finally:
            conn.close()

        return results

    def export_target_data(self, target_id: int, formats: List[str] = None) -> dict:
        """Export all data for a target in multiple formats."""
        if formats is None:
            formats = ["json", "csv"]

        conn = self.connect(str(self.db_path))

        try:
            # Get target info
            target = conn.execute(
                "SELECT id, platform, username FROM targets WHERE id=?",
                [target_id]
            ).fetchone()

            if not target:
                return {"error": "Target not found"}

            data = {
                "target": {
                    "id": target[0],
                    "platform": target[1],
                    "username": target[2]
                },
                "profiles": [],
                "posts": [],
                "comments": []
            }

            # Get profile snapshots
            profiles = conn.execute(
                "SELECT * FROM profile_snapshots WHERE target_id=? ORDER BY captured_at DESC",
                [target_id]
            ).fetchall()

            data["profiles"] = [dict(row) for row in profiles]

            # Get posts
            posts = conn.execute(
                "SELECT * FROM posts WHERE target_id=? ORDER BY taken_at DESC",
                [target_id]
            ).fetchall()

            data["posts"] = [dict(row) for row in posts]

            # Get comments
            comments = conn.execute(
                "SELECT * FROM comments WHERE target_id=? ORDER BY id DESC LIMIT 1000",
                [target_id]
            ).fetchall()

            data["comments"] = [dict(row) for row in comments]

            return data

        finally:
            conn.close()

    def get_statistics(self) -> dict:
        """Get overall platform statistics."""
        conn = self.connect(str(self.db_path))

        try:
            stats = {
                "targets": conn.execute("SELECT COUNT(*) FROM targets").fetchone()[0],
                "platforms": conn.execute(
                    "SELECT COUNT(DISTINCT platform) FROM targets"
                ).fetchone()[0],
                "profiles": conn.execute(
                    "SELECT COUNT(DISTINCT target_id) FROM profile_snapshots"
                ).fetchone()[0],
                "posts": conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0],
                "comments": conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0],
                "total_followers": conn.execute(
                    "SELECT COALESCE(SUM(follower_count), 0) FROM profile_snapshots p "
                    "WHERE captured_at = (SELECT MAX(captured_at) FROM profile_snapshots WHERE target_id = p.target_id)"
                ).fetchone()[0],
                "scrape_runs": conn.execute("SELECT COUNT(*) FROM scrape_runs").fetchone()[0],
                "media_files": conn.execute("SELECT COUNT(*) FROM media").fetchone()[0],
            }

            # Platform breakdown
            platform_stats = conn.execute(
                "SELECT platform, COUNT(*) as count FROM targets GROUP BY platform"
            ).fetchall()

            stats["by_platform"] = {row[0]: row[1] for row in platform_stats}

            return stats

        finally:
            conn.close()

    def cleanup_old_data(self, days_old: int = 90) -> dict:
        """Clean up old data to free space."""
        from datetime import datetime, timedelta

        cutoff_date = (datetime.now() - timedelta(days=days_old)).isoformat()
        conn = self.connect(str(self.db_path))

        try:
            results = {}

            # Delete old profile snapshots (keep latest)
            old_profiles = conn.execute(
                "SELECT COUNT(*) FROM profile_snapshots WHERE captured_at < ? "
                "AND target_id NOT IN (SELECT target_id FROM profile_snapshots WHERE captured_at >= ?)",
                [cutoff_date, cutoff_date]
            ).fetchone()[0]

            conn.execute(
                "DELETE FROM profile_snapshots WHERE captured_at < ? "
                "AND target_id NOT IN (SELECT target_id FROM profile_snapshots WHERE captured_at >= ?)",
                [cutoff_date, cutoff_date]
            )

            results["old_profiles_deleted"] = old_profiles

            # Delete old scrape runs
            old_runs = conn.execute(
                "SELECT COUNT(*) FROM scrape_runs WHERE started_at < ?",
                [cutoff_date]
            ).fetchone()[0]

            conn.execute("DELETE FROM scrape_runs WHERE started_at < ?", [cutoff_date])
            results["old_scrape_runs_deleted"] = old_runs

            conn.commit()

            # Vacuum to reclaim space
            conn.execute("VACUUM")

            return results

        finally:
            conn.close()
