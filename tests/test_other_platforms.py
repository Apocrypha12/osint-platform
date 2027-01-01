import json
from types import SimpleNamespace

import pytest

from adapters import snapchat, tiktok, x
from db import connect, init_db
from models import Post, Profile
from registry import get_adapter
from tracker import FollowerTracker


def adapter(platform, tmp_path):
    return get_adapter(platform, tmp_path / "sessions")


def video(name, date, **counts):
    return {"@type": "VideoObject", "url": f"https://www.snapchat.com/@a/spotlight/{name}", "name": name,
            "uploadDate": date, "contentUrl": f"https://cdn.test/{name}.mp4", "thumbnailUrl": f"https://cdn.test/{name}",
            "interactionStatistic": [{"interactionType": {"@type": k}, "userInteractionCount": v} for k, v in counts.items()]}


def test_snapchat_videos_newest_first_without_repeats(tmp_path, monkeypatch):
    old, new = video("Spotlight Snap", "2026-01-01T00:00:00.000Z"), video("Launch", "2026-02-01T00:00:00.000Z", LikeAction=5, CommentAction=2)
    blocks = [{"@type": "ProfilePage"}, old, new, {"@type": "ItemList", "itemListElement": [{"item": new}, old]}]
    page = "".join(f'<script type="application/ld+json">{json.dumps(b)}</script>' for b in blocks)
    monkeypatch.setattr(snapchat, "fetch", lambda *a: SimpleNamespace(text=page))

    posts = list(adapter("snapchat", tmp_path).get_posts(Profile("snapchat", None, "a")))

    assert [(p.caption, p.like_count, p.comment_count) for p in posts] == [("Launch", 5, 2), (None, None, None)]
    assert posts[0].media_urls == ["https://cdn.test/Launch.mp4"]
    assert posts[0].post_id.isalnum() and posts[0].post_id != posts[1].post_id


class FakeYoutube:
    listing, video = [], {}

    def __init__(self, options):
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def extract_info(self, url, **kwargs):
        if "extract_flat" in self.options:
            return {"entries": iter(self.listing)}
        if isinstance(self.video, Exception):
            raise self.video
        with open(self.options["outtmpl"], "wb") as file:
            file.write(b"video")
        return self.video


def test_tiktok_fills_in_likes_the_list_left_out(tmp_path, monkeypatch):
    monkeypatch.setattr(tiktok, "YoutubeDL", FakeYoutube)
    FakeYoutube.listing = [{"id": "9", "description": "hi", "timestamp": 1767225600, "like_count": 0, "comment_count": 4}]
    FakeYoutube.video = {"like_count": 70, "comment_count": 5}
    reader = adapter("tiktok", tmp_path)
    post = next(reader.get_posts(Profile("tiktok", "1", "a")))

    assert post.like_count is None
    assert post.url == "https://www.tiktok.com/@a/video/9"
    assert reader.save_media(post, tmp_path) == ["9_1.mp4"]
    assert (post.like_count, post.comment_count) == (70, 5)


def test_tiktok_photo_posts_are_kept_and_blocked_ones_tried_again(tmp_path, monkeypatch):
    monkeypatch.setattr(tiktok, "YoutubeDL", FakeYoutube)
    reader, post = adapter("tiktok", tmp_path), Post("9", "u")
    FakeYoutube.video = tiktok.DownloadError("ERROR: [TikTok] 9: No video formats found!")
    assert reader.save_media(post, tmp_path) == []
    FakeYoutube.video = tiktok.DownloadError("ERROR: blocked")
    assert reader.save_media(post, tmp_path) is None


def test_a_later_list_without_likes_keeps_the_saved_ones(tmp_path):
    path = tmp_path / "t.db"
    init_db(path)
    conn = connect(path)
    conn.execute("INSERT INTO targets (platform, username, added_at) VALUES ('tiktok', 'a', 'x')")
    conn.commit()
    likes = iter([70, None])
    reader = SimpleNamespace(get_posts=lambda profile: [Post("9", "u", like_count=next(likes))])
    tracker = FollowerTracker(path, reader, "tiktok", "a", save_media=False)
    tracker.poll_posts()
    tracker.poll_posts()
    assert conn.execute("SELECT like_count FROM posts").fetchone()[0] == 70


def reply(monkeypatch, *bodies, status=200):
    asked, queue = [], list(bodies)

    def get(url, params, headers, timeout):
        asked.append((url, dict(params), headers))
        return SimpleNamespace(status_code=status, json=lambda: queue.pop(0))

    monkeypatch.setenv("X_BEARER_TOKEN", "test-token")
    monkeypatch.setattr(x.requests, "get", get)
    return asked


def test_x_reads_posts_with_their_media_page_by_page(tmp_path, monkeypatch):
    def tweet(name, **extra):
        return {"id": name, "text": f"about {name}", "created_at": "2026-01-01T00:00:00.000Z",
                "public_metrics": {"like_count": 3, "reply_count": 1}, **extra}

    asked = reply(
        monkeypatch,
        {"data": [tweet("1", attachments={"media_keys": ["v"]})], "meta": {"next_token": "two"},
         "includes": {"media": [{"media_key": "v", "type": "video", "preview_image_url": "https://cdn.test/v.jpg", "variants": [
             {"content_type": "application/x-mpegURL", "url": "list"},
             {"content_type": "video/mp4", "bit_rate": 1, "url": "low"}, {"content_type": "video/mp4", "bit_rate": 9, "url": "high"}]}]}},
        {"data": [tweet("2")], "meta": {}},
    )
    posts = list(adapter("x", tmp_path).get_posts(Profile("x", "7", "a")))

    assert [(p.post_id, p.media_urls, p.cover_url) for p in posts] == [("1", ["high"], "https://cdn.test/v.jpg"), ("2", [], None)]
    assert "pagination_token" not in asked[0][1] and asked[1][1]["pagination_token"] == "two"
    assert asked[0][2] == {"Authorization": "Bearer test-token"}


def test_x_says_what_is_missing(tmp_path, monkeypatch):
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="set_x_token"):
        adapter("x", tmp_path).get_profile("a")
    reply(monkeypatch, {}, status=401)
    with pytest.raises(RuntimeError, match="token was rejected"):
        adapter("x", tmp_path).get_profile("a")


def test_x_is_marked_as_paid(tmp_path):
    assert adapter("x", tmp_path).paid and not adapter("tiktok", tmp_path).paid


def test_a_tiktok_account_without_videos_is_not_an_error(tmp_path, monkeypatch):
    class Empty(FakeYoutube):
        def extract_info(self, url, **kwargs):
            raise tiktok.DownloadError("ERROR: [tiktok:user] a: This account does not have any videos posted")

    monkeypatch.setattr(tiktok, "YoutubeDL", Empty)
    assert list(adapter("tiktok", tmp_path).get_posts(Profile("tiktok", "1", "a"))) == []
