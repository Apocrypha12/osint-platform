"""Tracker method for outbound comments scanning.

Add to tracker.py Tracker class:
"""
import json
from db import connect, utcnow_iso


def poll_outbound(self, *, max_accounts: int = 20) -> dict:
    """Scan target's outbound comments (on-demand, not scheduled).

    Samples the target's following list and scans recent posts for their
    comments. Results are stored with source='outbound' for analysis queries.

    Args:
        max_accounts: Number of followed accounts to sample (default 20)

    Returns: {"outbound_comments": count}

    Raises:
        NotSupported: If platform doesn't support outbound comment collection
    """
    from adapter import Capability

    conn = connect(self.db_path)
    run_id = self._start_run(conn, None, "outbound_comments")
    try:
        if not self.adapter.supports(Capability.OUTBOUND_COMMENTS):
            raise NotSupported(
                f"{self.platform} has no outbound-comment pass")

        profile = self.adapter.get_profile(self.username)
        target_id = self._upsert_target(conn, profile)
        conn.execute("UPDATE scrape_runs SET target_id=? WHERE id=?",
                     (target_id, run_id))

        comments = self.adapter.get_outbound_comments(
            self.username, max_accounts=max_accounts)

        now = utcnow_iso()
        inserted = 0
        for c in comments:
            cursor = conn.execute(
                """INSERT OR IGNORE INTO comments
                       (platform, comment_id, post_id, author_id, author_username,
                        text, like_count, created_at, captured_at, raw_json, source,
                        post_author_id, post_author_username)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'outbound', ?, ?)""",
                (self.platform, c.comment_id, c.post_id, c.author_id,
                 c.author_username, c.text, c.like_count,
                 c.created_at.isoformat() if c.created_at else None,
                 now, json.dumps(c.raw),
                 c.post_author_id, c.post_author_username),
            )
            if cursor.rowcount > 0:
                inserted += 1

        conn.commit()
        self._finish_run(conn, run_id, "ok", inserted)
        return {"outbound_comments": inserted}

    except Exception as e:
        conn.rollback()
        self._finish_run(conn, run_id, "error", 0, repr(e))
        raise
    finally:
        conn.close()
