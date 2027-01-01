"""Run with: python -m pytest tests/test_posts.py"""
from types import SimpleNamespace

import instaloader
import pytest

import run_scheduler
from adapter import Capability
from adapters.instagram import InstagramAdapter
from db import connect, init_db
from models import Post


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "t.db"
    init_db(path)
    conn = connect(path)
    conn.executemany("INSERT INTO targets (platform, username, added_at) VALUES (?, ?, 'x')",
                     [("instagram", "a"), ("tiktok", "b"), ("instagram", "bad"), ("instagram", "c")])
    conn.commit()
    conn.close()
    monkeypatch.setattr(run_scheduler.time, "sleep", lambda s: None)
    return path


def adapter(count=8):
    def get_posts(profile):
        if profile.username == "bad":
            raise RuntimeError("login")
        for n in range(count, 0, -1):
            yield Post(post_id=f"{profile.username}{n}", url="u", caption="", taken_at=None, media_urls=[])
    return SimpleNamespace(capabilities=Capability.PROFILE | Capability.POSTS, get_posts=get_posts)


def counts(path):
    conn = connect(path)
    rows = dict(conn.execute("SELECT t.username, COUNT(p.id) FROM targets t LEFT JOIN posts p ON p.target_id=t.id GROUP BY t.id").fetchall())
    conn.close()
    return rows


def test_recent_posts_then_full(db_path, monkeypatch, capsys):
    plain = SimpleNamespace(capabilities=Capability.PROFILE)
    monkeypatch.setattr(run_scheduler, "adapter_factory", lambda p: plain if p == "tiktok" else adapter())
    run_scheduler.save_recent_posts(db_path, 5)
    assert counts(db_path) == {"a": 5, "b": 0, "bad": 0, "c": 5}
    assert "bad: stopped early, login" in capsys.readouterr().out
    monkeypatch.setattr(run_scheduler, "adapter_factory", lambda p: plain if p == "tiktok" else adapter(10))
    run_scheduler.save_recent_posts(db_path, 5)
    assert counts(db_path)["a"] == 7
    run_scheduler.save_posts(db_path, 1)
    assert counts(db_path)["a"] == 10


def test_stops_after_two_failures(db_path, monkeypatch):
    def broken(profile):
        raise RuntimeError("429")
    monkeypatch.setattr(run_scheduler, "adapter_factory",
                        lambda p: SimpleNamespace(capabilities=Capability.POSTS, get_posts=broken))
    with pytest.raises(SystemExit, match="two failures"):
        run_scheduler.save_recent_posts(db_path, 5)


@pytest.mark.parametrize("named, message", [(True, "only after a login"), (False, "does not exist")])
def test_restricted_profile(monkeypatch, tmp_path, named, message):
    def missing(context, username):
        raise instaloader.ProfileNotExistsException("Profile x does not exist.")
    monkeypatch.setattr(instaloader.Profile, "from_username", missing)
    monkeypatch.setattr(InstagramAdapter, "_page_names_account", staticmethod(lambda c, u: named))
    with pytest.raises(RuntimeError, match=message):
        InstagramAdapter(tmp_path).get_profile("x")
