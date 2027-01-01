from types import SimpleNamespace

import pytest

import db as database
from adapters import hikerapi
from scripts.pin_provider import pin
from tracker import FollowerTracker


class NoFreeLookup:
    def fetch_profile_status(self, *args, **kwargs):
        raise AssertionError("a pinned target must not use the no-login methods")


def make_db(tmp_path):
    path = tmp_path / "t.db"
    database.init_db(path)
    conn = database.connect(path)
    conn.execute("INSERT INTO targets (platform, username, status, added_at) VALUES ('instagram','a','restricted','x')")
    conn.commit()
    return path, conn


def test_pinned_target_is_checked_through_the_provider(tmp_path, monkeypatch):
    path, conn = make_db(tmp_path)
    pin(path, "a", "hikerapi")
    monkeypatch.setenv("HIKERAPI_KEY", "test-key")
    user = {"pk": "7", "username": "a", "follower_count": 5, "following_count": 6, "media_count": 8}
    monkeypatch.setattr(hikerapi.requests, "get",
                        lambda *a, **k: SimpleNamespace(status_code=200, json=lambda: user))

    FollowerTracker(path, NoFreeLookup(), "instagram", "a").poll_profile()

    assert conn.execute("SELECT status FROM targets").fetchone()["status"] == "active"
    row = conn.execute("SELECT * FROM profile_snapshots").fetchone()
    assert (row["follower_count"], row["following_count"], row["post_count"]) == (5, 6, 8)


def test_missing_key_fails_without_falling_back(tmp_path, monkeypatch):
    path, conn = make_db(tmp_path)
    pin(path, "a", "hikerapi")
    monkeypatch.delenv("HIKERAPI_KEY", raising=False)

    with pytest.raises(RuntimeError, match="HIKERAPI_KEY"):
        FollowerTracker(path, NoFreeLookup(), "instagram", "a").poll_profile()
    assert conn.execute("SELECT status FROM targets").fetchone()["status"] == "restricted"


def test_unknown_provider_is_refused(tmp_path):
    path, _ = make_db(tmp_path)
    with pytest.raises(SystemExit):
        pin(path, "a", "nope")


def media(code, **extra):
    return {"code": code, "1ltaken_at": 1767225600, "caption": {"text": f"about {code}"}, "like_count": 3,
            "comment_count": 1, "image_versions2": {"candidates": [
                {"width": 320, "url": f"https://cdn.test/{code}-small"}, {"width": 1080, "url": f"https://cdn.test/{code}"}]},
            **extra}


def serve(monkeypatch, pages):
    asked = []

    def get(url, params, headers, timeout):
        asked.append((url.split(".com")[1], params))
        return SimpleNamespace(status_code=200, json=lambda: pages[params.get("next_page_id")])

    monkeypatch.setenv("HIKERAPI_KEY", "test-key")
    monkeypatch.setattr(hikerapi.requests, "get", get)
    return asked


PAGES = {
    None: {"response": {"items": [
        media("pinned", timeline_pinned_user_ids=[7]),
        media("video", video_versions=[{"url": "https://cdn.test/video.mp4"}]),
    ]}, "next_page_id": "two"},
    "two": {"response": {"items": [
        media("album", image_versions2=None, carousel_media=[media("a1"), media("a2")], caption=None),
    ]}, "next_page_id": None},
}


def test_pinned_target_saves_posts_through_the_provider(tmp_path, monkeypatch):
    path, conn = make_db(tmp_path)
    conn.execute("UPDATE targets SET user_id = '7'")
    conn.commit()
    pin(path, "a", "hikerapi")
    asked = serve(monkeypatch, PAGES)

    result = FollowerTracker(path, NoFreeLookup(), "instagram", "a", save_media=False).poll_posts()

    assert result["new"] == 3
    assert asked == [("/g2/user/medias", {"user_id": "7"}), ("/g2/user/medias", {"user_id": "7", "next_page_id": "two"})]
    rows = {r["post_id"]: r for r in conn.execute("SELECT * FROM posts")}
    assert rows["video"]["caption"] == "about video"
    assert rows["album"]["caption"] is None
    assert rows["video"]["taken_at"] == "2026-01-01T00:00:00+00:00"


def test_post_media_and_pinned_flag(monkeypatch):
    serve(monkeypatch, PAGES)
    posts = list(hikerapi.HikerApiAdapter("sessions").get_posts(hikerapi.Profile("instagram", "7", "a")))

    assert [p.is_pinned for p in posts] == [True, False, False]
    assert posts[1].media_urls == ["https://cdn.test/video.mp4"]
    assert posts[1].cover_url == "https://cdn.test/video"
    assert posts[2].media_urls == ["https://cdn.test/a1", "https://cdn.test/a2"]
    assert posts[2].cover_url == "https://cdn.test/a1"


def test_a_limit_does_not_pay_for_pages_it_does_not_need(tmp_path, monkeypatch):
    path, conn = make_db(tmp_path)
    conn.execute("UPDATE targets SET user_id = '7'")
    conn.commit()
    pin(path, "a", "hikerapi")
    asked = serve(monkeypatch, PAGES)
    FollowerTracker(path, NoFreeLookup(), "instagram", "a", save_media=False).poll_posts(limit=2)
    assert len(asked) == 1
