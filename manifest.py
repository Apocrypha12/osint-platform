from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Iterator

from adapter import PlatformAdapter, Capability, NotSupported, AuthRequired
from media_downloader import MediaDownloader
from db import connect, utcnow_iso


@dataclass
class MediaRef:
    """Reference to a downloaded media file."""

    url: str
    path: str
    sha256: str
    bytes: int
    cached: bool


@dataclass
class PostEntry:
    """A post with downloaded media."""

    post_id: str
    url: str
    caption: str | None
    taken_at: str | None
    like_count: int | None
    comment_count: int | None
    media: list[MediaRef]


@dataclass
class StoryEntry:
    """A story with downloaded media."""

    story_id: str
    expires_at: str | None
    media: list[MediaRef]


@dataclass
class HighlightEntry:
    """A highlight with downloaded media."""

    highlight_id: str
    title: str | None
    media: list[MediaRef]


@dataclass
class ProfileManifest:
    """Top-level export for a profile."""

    platform: str
    user_id: str
    username: str
    display_name: str | None
    bio: str | None
    avatar: MediaRef | None
    follower_count: int | None
    following_count: int | None
    post_count: int | None
    is_private: bool
    captured_at: str
    posts: list[PostEntry]
    stories: list[StoryEntry]
    highlights: list[HighlightEntry]


class ManifestBuilder:
    """Build a downloadable manifest (JSON + media files) for a profile."""

    def __init__(
        self,
        db_path: Path,
        adapter: PlatformAdapter,
        platform: str,
        username: str,
        media_downloader: MediaDownloader,
    ):
        self.db_path = db_path
        self.adapter = adapter
        self.platform = platform
        self.username = username
        self.dl = media_downloader

    def build(
        self,
        include_posts: bool = True,
        include_stories: bool = True,
        include_highlights: bool = True,
        post_limit: int | None = None,
    ) -> ProfileManifest:
        """Build a complete manifest with all available data."""

        # Fetch profile
        profile = self.adapter.get_profile(self.username)

        # Download avatar
        avatar = None
        if profile.avatar_url:
            try:
                result = self.dl.download(
                    self.platform,
                    profile.user_id,
                    "avatar",
                    "profile_pic",
                    profile.avatar_url,
                )
                avatar = MediaRef(
                    url=profile.avatar_url,
                    path=result["path"],
                    sha256=result["sha256"],
                    bytes=result["bytes"],
                    cached=result["cached"],
                )
            except Exception as e:
                print(f"[WARN] Failed to download avatar: {e}")

        # Posts
        posts = []
        if include_posts and self.adapter.supports(Capability.POSTS):
            for i, post in enumerate(self.adapter.get_posts(profile, post_limit)):
                if post_limit and i >= post_limit:
                    break

                media = []
                if post.media_urls:
                    media_results = self.dl.download_many(
                        self.platform, profile.user_id, post.media_urls, "post"
                    )
                    for j, mr in enumerate(media_results):
                        if "error" not in mr:
                            media.append(
                                MediaRef(
                                    url=post.media_urls[j],
                                    path=mr["path"],
                                    sha256=mr["sha256"],
                                    bytes=mr["bytes"],
                                    cached=mr["cached"],
                                )
                            )

                posts.append(
                    PostEntry(
                        post_id=post.post_id,
                        url=post.url,
                        caption=post.caption,
                        taken_at=post.taken_at.isoformat() if post.taken_at else None,
                        like_count=post.like_count,
                        comment_count=post.comment_count,
                        media=media,
                    )
                )

        # Stories
        stories = []
        if include_stories and self.adapter.supports(Capability.STORIES):
            try:
                for story in self.adapter.get_stories(profile):
                    media = []
                    if story.media_urls:
                        media_results = self.dl.download_many(
                            self.platform, profile.user_id, story.media_urls, "story"
                        )
                        for j, mr in enumerate(media_results):
                            if "error" not in mr:
                                media.append(
                                    MediaRef(
                                        url=story.media_urls[j],
                                        path=mr["path"],
                                        sha256=mr["sha256"],
                                        bytes=mr["bytes"],
                                        cached=mr["cached"],
                                    )
                                )

                    stories.append(
                        StoryEntry(
                            story_id=story.story_id,
                            expires_at=story.expires_at.isoformat()
                            if story.expires_at
                            else None,
                            media=media,
                        )
                    )
            except (NotSupported, AuthRequired) as e:
                print(f"[WARN] Stories unavailable: {e}")

        # Highlights
        highlights = []
        if include_highlights and self.adapter.supports(Capability.HIGHLIGHTS):
            try:
                for h in self.adapter.get_highlights(profile):
                    media = []
                    if h.media_urls:
                        media_results = self.dl.download_many(
                            self.platform, profile.user_id, h.media_urls, "highlight"
                        )
                        for j, mr in enumerate(media_results):
                            if "error" not in mr:
                                media.append(
                                    MediaRef(
                                        url=h.media_urls[j],
                                        path=mr["path"],
                                        sha256=mr["sha256"],
                                        bytes=mr["bytes"],
                                        cached=mr["cached"],
                                    )
                                )

                    highlights.append(
                        HighlightEntry(
                            highlight_id=h.highlight_id,
                            title=h.title,
                            media=media,
                        )
                    )
            except (NotSupported, AuthRequired) as e:
                print(f"[WARN] Highlights unavailable: {e}")

        return ProfileManifest(
            platform=self.platform,
            user_id=profile.user_id,
            username=profile.username,
            display_name=profile.display_name,
            bio=profile.bio,
            avatar=avatar,
            follower_count=profile.follower_count,
            following_count=profile.following_count,
            post_count=profile.post_count,
            is_private=profile.is_private,
            captured_at=utcnow_iso(),
            posts=posts,
            stories=stories,
            highlights=highlights,
        )

    def export_json(self, manifest: ProfileManifest, out_path: Path) -> None:
        """Export manifest to JSON."""
        data = asdict(manifest)
        with open(out_path, "w") as f:
            json.dump(data, f, indent=2)

    def export_index_html(self, manifest: ProfileManifest, out_path: Path) -> None:
        """Generate a browsable HTML index of the manifest."""
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{manifest.username} @ {manifest.platform}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 20px; }}
        .header {{ display: flex; align-items: center; gap: 20px; margin-bottom: 30px; }}
        .avatar {{ width: 100px; height: 100px; border-radius: 50%; }}
        .stats {{ display: flex; gap: 20px; font-size: 14px; color: #666; }}
        .posts {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 15px; }}
        .post {{ border: 1px solid #ddd; border-radius: 8px; overflow: hidden; }}
        .post img {{ width: 100%; height: 200px; object-fit: cover; }}
        .post-info {{ padding: 10px; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="header">
"""
        if manifest.avatar:
            html += f'        <img class="avatar" src="{manifest.avatar.path}" alt="avatar">\n'

        html += f"""        <div>
            <h1>{manifest.display_name or manifest.username}</h1>
            <p>{manifest.bio or ""}</p>
            <div class="stats">
                <div><strong>{manifest.follower_count or "—"}</strong> followers</div>
                <div><strong>{manifest.following_count or "—"}</strong> following</div>
                <div><strong>{len(manifest.posts)}</strong> posts</div>
            </div>
        </div>
    </div>

    <h2>Posts</h2>
    <div class="posts">
"""

        for post in manifest.posts:
            caption = post.caption or ""
            if caption:
                caption = caption.replace('"', "&quot;")[:100]
            html += f"""        <div class="post">
"""
            if post.media:
                html += f'            <img src="{post.media[0].path}" alt="post">\n'
            html += f"""            <div class="post-info">
                <p title="{caption}">{caption}</p>
                <small>❤️ {post.like_count or 0} 💬 {post.comment_count or 0}</small>
            </div>
        </div>
"""

        html += """    </div>
</body>
</html>"""

        with open(out_path, "w") as f:
            f.write(html)
