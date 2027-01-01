"""Update Comment model to include post author information.

In models.py, update the Comment dataclass:
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Comment:
    """Social media comment with post author tracking."""
    platform: str
    comment_id: str
    post_id: str
    author_id: str
    author_username: str | None = None
    text: str | None = None
    like_count: int | None = None
    created_at: datetime | None = None
    post_author_id: str | None = None              # NEW: platform uid of post owner
    post_author_username: str | None = None        # NEW: username of post owner
    raw: dict[str, Any] = field(default_factory=dict)

    # Only outbound comments have post_author fields populated
    # Inbound comments (on target's own posts) leave these NULL — owner is target
