"""Phase 3: Webhook alerts for events."""
from __future__ import annotations

import httpx


def notify(config: dict | None, event: dict) -> None:
    """Send event to webhook URL (JSON POST).

    Supports Discord, Telegram, Slack, or custom endpoints.
    Silently fails if webhook_url not configured or request fails.
    Alerts must never break a poll.

    Args:
        config: config dict with optional "webhook_url" key
        event: event dict to POST as JSON
    """
    url = (config or {}).get("webhook_url")
    if not url:
        return

    try:
        httpx.post(url, json=event, timeout=10)
    except httpx.HTTPError:
        pass  # alerts must never break polling


# Integration point in tracker.py:
#
# from alerts import notify
#
# # Inside tracker._record_profile_changes:
# for c in changes:
#     conn.execute(...)
#     notify(self.config, {
#         "type": "profile_change",
#         "target_id": target_id,
#         "field": c["field"],
#         "old_value": c["old"],
#         "new_value": c["new"],
#     })
#
# # Inside tracker._detect_deleted_posts:
# for pid in existing - seen:
#     conn.execute(...)  # mark deleted
#     notify(self.config, {
#         "type": "post_deleted",
#         "target_id": target_id,
#         "post_id": pid,
#         "platform": platform,
#     })
#
# # Inside tracker.poll / follow_events:
# for event in follow_events:
#     conn.execute(...)  # insert
#     notify(self.config, {
#         "type": event["type"],  # "follow" or "unfollow"
#         "target_id": target_id,
#         "user_id": event["user_id"],
#         "username": event["username"],
#     })
