"""Base adapter for platform-specific scrapers."""
from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Flag, auto
from pathlib import Path
from typing import Iterator, Optional

from models import Profile, Post, FollowerRecord, Comment, Story, Highlight


class Capability(Flag):
    """Platform capabilities."""
    PROFILE = auto()
    POSTS = auto()
    FOLLOWERS = auto()
    FOLLOWING = auto()
    STORIES = auto()
    HIGHLIGHTS = auto()
    COMMENTS = auto()
    COLLAB_POSTS = auto()


class NotSupported(Exception):
    """Capability not supported."""
    pass


class AuthRequired(Exception):
    """Authentication required."""
    pass


class PlatformAdapter(ABC):
    """Base class for platform-specific adapters."""

    platform: str = "unknown"
    capabilities: Capability = Capability.PROFILE
    paid = False  # a paid platform is never read for new posts by itself
    short_list = False  # the list is short and can gain older posts, so it is always read to the end

    def __init__(self, session_dir: Path | str, config: dict = None, downloader=None):
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.config = config or {}
        self.downloader = downloader
        self._authed = False

    def authenticate(self) -> bool:
        """Authenticate with the platform."""
        return False

    def supports(self, capability: Capability) -> bool:
        """Check if platform supports a capability."""
        return bool(self.capabilities & capability)

    @abstractmethod
    def get_profile(self, username: str) -> Profile:
        """Get profile information."""
        pass

    def get_posts(self, profile: Profile, limit: int = None) -> Iterator[Post]:
        """Get posts from a profile."""
        if not self.supports(Capability.POSTS):
            raise NotSupported("POSTS not supported")
        return []

    def get_followers(self, profile: Profile, limit: int = None) -> Iterator[FollowerRecord]:
        """Get followers of a profile."""
        if not self.supports(Capability.FOLLOWERS):
            raise NotSupported("FOLLOWERS not supported")
        return []

    def get_following(self, profile: Profile, limit: int = None) -> Iterator[FollowerRecord]:
        """Get accounts followed by a profile."""
        if not self.supports(Capability.FOLLOWING):
            raise NotSupported("FOLLOWING not supported")
        return []

    def get_comments(self, post: Post) -> Iterator[Comment]:
        """Get comments on a post."""
        if not self.supports(Capability.COMMENTS):
            raise NotSupported("COMMENTS not supported")
        return []

    def get_stories(self, profile: Profile) -> Iterator[Story]:
        """Get stories from a profile."""
        if not self.supports(Capability.STORIES):
            raise NotSupported("STORIES not supported")
        return []

    def get_highlights(self, profile: Profile) -> Iterator[Highlight]:
        """Get highlights from a profile."""
        if not self.supports(Capability.HIGHLIGHTS):
            raise NotSupported("HIGHLIGHTS not supported")
        return []
