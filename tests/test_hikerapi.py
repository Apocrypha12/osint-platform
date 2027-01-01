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
