import json
import os
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from adapters import snapchat, threads, tiktok, x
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


def test_x_says_when_the_token_is_rejected(tmp_path, monkeypatch):
    reply(monkeypatch, {}, status=401)
    with pytest.raises(RuntimeError, match="token was rejected"):
        adapter("x", tmp_path).get_profile("a")


def test_only_the_token_makes_x_paid(tmp_path, monkeypatch):
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    assert not adapter("x", tmp_path).paid
    monkeypatch.setenv("X_BEARER_TOKEN", "t")
    assert adapter("x", tmp_path).paid


def free_x(monkeypatch, pages):
    """Pages by (list name, cursor); a number instead of a page is an error status."""
    def get(url, params, headers, timeout):
        assert "Authorization" not in headers
        body = pages[(url.rsplit("/", 1)[1], (params or {}).get("cursor"))]
        return SimpleNamespace(status_code=body if isinstance(body, int) else 200, json=lambda: body)

    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    monkeypatch.setattr(x.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(x.requests, "get", get)


def free_post(name, author="A", **extra):
    return {"id": name, "url": f"https://x.com/A/status/{name}", "text": name, "created_timestamp": 1767225600,
            "likes": 3, "replies": 1, "author": {"screen_name": author}, **extra}


def test_free_x_leaves_out_reposts_and_goes_on_with_older_media(tmp_path, monkeypatch):
    clip = {"all": [{"type": "video", "url": "huge.mp4", "thumbnail_url": "v.jpg", "formats": [
        {"container": "m3u8", "url": "list"}, {"container": "mp4", "bitrate": 900_000, "url": "small.mp4"},
        {"container": "mp4", "bitrate": 2_176_000, "url": "v.mp4"}, {"container": "mp4", "bitrate": 9_000_000, "url": "huge.mp4"}]}, {"type": "photo", "url": "p.jpg"}]}
    free_x(monkeypatch, {
        ("statuses", None): {"results": [free_post("5"), free_post("9", author="B"), free_post("2", reposted_by={}),
                                         free_post("3", reposted_by={"screen_name": "A"}), free_post("8", media=clip)],
                             "cursor": {"bottom": "s2"}},
        ("statuses", "s2"): 500,
        ("media", None): {"results": [free_post("8", media=clip), free_post("1", media=clip)], "cursor": {"bottom": "m2"}},
        ("media", "m2"): {"results": [], "cursor": {"bottom": "m3"}},
    })
    posts = list(adapter("x", tmp_path).get_posts(Profile("x", "7", "a")))

    assert [p.post_id for p in posts] == ["8", "5", "2", "1"]
    assert (posts[0].media_urls, posts[0].cover_url) == (["v.mp4", "p.jpg"], "v.jpg")
    assert (posts[1].media_urls, posts[1].cover_url) == ([], None)


def test_free_x_still_gets_photos_when_the_full_list_is_down(tmp_path, monkeypatch):
    free_x(monkeypatch, {("statuses", None): 500, ("media", None): {"results": [free_post("4")], "cursor": {}}})
    assert [p.post_id for p in adapter("x", tmp_path).get_posts(Profile("x", "7", "a"))] == ["4"]


def test_free_x_does_not_believe_the_first_not_found(tmp_path, monkeypatch):
    user = {"id": "7", "screen_name": "a", "name": "A", "followers": 1, "following": 2, "statuses": 3}
    answers = iter([404, 500, {"user": user}])

    def get(*args, **kwargs):
        body = next(answers)
        return SimpleNamespace(status_code=body if isinstance(body, int) else 200, json=lambda: body)

    free_x(monkeypatch, {})
    monkeypatch.setattr(x.requests, "get", get)
    assert adapter("x", tmp_path).get_profile("a").follower_count == 1


def test_free_x_says_when_only_text_posts_are_missing(tmp_path, monkeypatch):
    free_x(monkeypatch, {("statuses", None): 500, ("media", None): {"results": [], "cursor": {}}})
    with pytest.raises(RuntimeError, match="text-only posts"):
        list(adapter("x", tmp_path).get_posts(Profile("x", "7", "a")))


def test_free_x_reports_a_missing_account_and_an_outage(tmp_path, monkeypatch):
    free_x(monkeypatch, {("nobody", None): 404, ("a", None): 500, ("statuses", None): 500, ("media", None): 500})
    with pytest.raises(RuntimeError, match="may not exist, or the service is busy"):
        adapter("x", tmp_path).get_profile("nobody")
    with pytest.raises(RuntimeError, match="not answering"):
        adapter("x", tmp_path).get_profile("a")
    with pytest.raises(RuntimeError, match="not answering"):
        list(adapter("x", tmp_path).get_posts(Profile("x", "7", "a")))


def test_a_tiktok_account_without_videos_is_not_an_error(tmp_path, monkeypatch):
    class Empty(FakeYoutube):
        def extract_info(self, url, **kwargs):
            raise tiktok.DownloadError("ERROR: [tiktok:user] a: This account does not have any videos posted")

    monkeypatch.setattr(tiktok, "YoutubeDL", Empty)
    assert list(adapter("tiktok", tmp_path).get_posts(Profile("tiktok", "1", "a"))) == []


def thread(pk, taken_at, user="a", **extra):
    return {"thread_items": [{"post": {"pk": pk, "code": f"c{pk}", "taken_at": taken_at, "user": {"username": user},
                                       "caption": {"text": f"text {pk}"}, "like_count": 3,
                                       "text_post_app_info": {"direct_reply_count": 1}, **extra}}]}


def threads_page(*items, count=3):
    data = json.dumps({"deep": [{"edges": [{"node": item} for item in items]}]})
    return (f'<meta property="og:description" content="5 Followers \u2022 {count} Threads"/>'
            f'<script type="application/json" data-x>{data}</script>')


def test_threads_posts_from_both_tabs_newest_first(tmp_path, monkeypatch):
    image = {"image_versions2": {"candidates": [{"url": "https://cdn.test/big.jpg"}, {"url": "https://cdn.test/small.jpg"}]}}
    clip = {**image, "video_versions": [{"url": "https://cdn.test/v.mp4"}]}
    text, album = thread("3", 300, video_versions=None, carousel_media=None), thread("1", 100, carousel_media=[image, clip])
    pages = {"": threads_page(text, thread("9", 900, user="someone")), "/media": threads_page(album, text)}
    monkeypatch.setattr(threads, "fetch", lambda url, name, headers: SimpleNamespace(text=pages[url.split("{}")[1]]))

    first, second = adapter("threads", tmp_path).get_posts(Profile("threads", None, "A"))

    assert (first.post_id, first.caption, first.like_count, first.comment_count) == ("3", "text 3", 3, 1)
    assert (first.media_urls, first.cover_url) == ([], None)
    assert second.url == "https://www.threads.com/@A/post/c1"
    assert second.media_urls == ["https://cdn.test/big.jpg", "https://cdn.test/v.mp4"]
    assert second.cover_url == "https://cdn.test/big.jpg"


def test_threads_hiding_its_posts_is_an_error_but_an_empty_account_is_not(tmp_path, monkeypatch):
    reader, who = adapter("threads", tmp_path), Profile("threads", None, "a")
    monkeypatch.setattr(threads, "fetch", lambda *a: SimpleNamespace(text=threads_page()))
    with pytest.raises(RuntimeError, match="did not show any posts"):
        list(reader.get_posts(who))
    monkeypatch.setattr(threads, "fetch", lambda *a: SimpleNamespace(text=threads_page(count=0)))
    assert list(reader.get_posts(who)) == []


def test_threads_adds_scrolled_posts_while_their_links_are_fresh(tmp_path, monkeypatch):
    reader, who = adapter("threads", tmp_path), Profile("threads", None, "A")
    file = tmp_path / "sessions" / "threads_a.json"
    file.write_text(json.dumps([thread("2", 200)["thread_items"][0]["post"]]), encoding="utf-8")
    monkeypatch.setattr(threads, "fetch", lambda *a: SimpleNamespace(text=threads_page(thread("3", 300))))
    assert [p.post_id for p in reader.get_posts(who)] == ["3", "2"]
    os.utime(file, (1, 1))
    assert [p.post_id for p in reader.get_posts(who)] == ["3"]


def test_older_posts_found_later_are_saved_but_are_not_news(tmp_path):
    path = tmp_path / "t.db"
    init_db(path)
    conn = connect(path)
    conn.execute("INSERT INTO targets (platform, username, added_at) VALUES ('threads', 'a', 'x')")
    conn.commit()
    when = lambda day: datetime(2026, 1, day, tzinfo=timezone.utc)
    lists = iter([[Post("5", "u", taken_at=when(5))], [Post(str(d), "u", taken_at=when(d)) for d in (6, 5, 1)]])
    reader = SimpleNamespace(short_list=True, get_posts=lambda profile: next(lists))
    tracker = FollowerTracker(path, reader, "threads", "a", save_media=False)
    tracker.poll_posts()
    assert tracker.poll_posts()["new"] == 2
    assert [r["post_id"] for r in conn.execute("SELECT post_id FROM post_events")] == ["6"]
