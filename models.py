"""Data models for OSINT platform."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Profile:
    """Social media user profile."""
    platform: str
    user_id: str
    username: str
    display_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    follower_count: Optional[int] = None
    following_count: Optional[int] = None
    post_count: Optional[int] = None
    is_private: bool = False
    raw: dict = None


@dataclass
class Post:
    """Social media post."""
    post_id: str
    url: str
    caption: Optional[str] = None
    taken_at: Optional[datetime] = None
    like_count: Optional[int] = None
    comment_count: Optional[int] = None
    media_urls: list[str] = None
    cover_url: Optional[str] = None
    is_pinned: bool = False


@dataclass
class FollowerRecord:
    """Follower record."""
    platform: str
    user_id: str
    username: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None


@dataclass
class Comment:
    """Comment on a post."""
    comment_id: str
    post_id: str
    user_id: str
    username: str
    text: str
    created_at: Optional[datetime] = None


@dataclass
class Story:
    """Story (Instagram/Snapchat style)."""
    story_id: str
    expires_at: Optional[datetime] = None
    media_urls: list[str] = None


@dataclass
class Highlight:
    """Highlight (Instagram style)."""
    highlight_id: str
    title: Optional[str] = None
    media_urls: list[str] = None
