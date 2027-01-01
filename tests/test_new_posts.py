from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from adapter import Capability
from db import connect, init_db
from models import Post, Profile
from tracker import FollowerTracker


class Account:
    """A stand-in platform whose posts can change between checks."""
    capabilities = Capability.PROFILE | Capability.POSTS

    def __init__(self, posts):
        self.posts, self.reads, self.broken = posts, 0, False

    def supports(self, capability):
        return capability in self.capabilities

    def get_profile(self, username):
        return Profile("tiktok", "7", username, follower_count=1, post_count=len(self.posts))

    def get_posts(self, profile):
        self.reads += 1
        if self.broken:
            raise RuntimeError("blocked")
        for name in reversed(self.posts):
            yield Post(post_id=name, url=f"u/{name}", taken_at=datetime(2026, 1, 1, tzinfo=timezone.utc), media_urls=[])


@pytest.fixture
def setup(tmp_path):
    path = tmp_path / "n.db"
    init_db(path)
    conn = connect(path)
    conn.execute("INSERT INTO targets (platform, username, added_at) VALUES ('tiktok', 'a', 'x')")
    conn.commit()
    account = Account(["p1", "p2"])
    tracker = FollowerTracker(path, account, "tiktok", "a", save_media=False)
    yield SimpleNamespace(conn=conn, account=account, tracker=tracker,
                          events=lambda: [r["post_id"] for r in conn.execute("SELECT post_id FROM post_events")])
    conn.close()


def collected(setup):
    setup.tracker.poll_all()
    setup.tracker.poll_posts()
    setup.account.reads = 0


def test_posts_are_left_alone_until_they_were_collected_once(setup):
    assert "skipped" in setup.tracker.poll_all()["posts"]
    assert setup.account.reads == 0


def test_a_check_finds_a_new_post_only_when_the_count_grows(setup):
    collected(setup)
    assert setup.tracker.poll_all()["posts"] == {"new": 0}
    assert setup.account.reads == 0
    setup.account.posts.append("p3")
    assert setup.tracker.poll_all()["posts"]["new"] == 1
    assert setup.events() == ["p3"]


def test_a_failed_fetch_is_tried_again_at_the_next_check(setup):
    collected(setup)
    setup.account.posts.append("p3")
    setup.account.broken = True
    assert "error" in setup.tracker.poll_all()["posts"]
    setup.account.broken = False
    assert setup.tracker.poll_all()["posts"]["new"] == 1


def test_a_post_after_a_deletion_is_still_found(setup):
    collected(setup)
    setup.account.posts.remove("p1")
    setup.tracker.poll_all()
    setup.account.posts.append("p3")
    assert setup.tracker.poll_all()["posts"]["new"] == 1


def test_paid_targets_are_never_fetched_automatically(setup):
    collected(setup)
    setup.conn.execute("UPDATE targets SET provider_override = 'hikerapi'")
    setup.conn.commit()
    setup.account.posts.append("p3")
    assert setup.tracker.poll_new_posts() == {"skipped": "each request is paid"}
    assert setup.account.reads == 0


def scheduled(setup, factory):
    from scheduler import SerialScheduler

    queue = SerialScheduler(setup.tracker.db_path, factory, save_media=False)
    queue.add_target("tiktok", "a")
    return queue


def test_a_new_target_is_checked_at_once_with_its_posts(setup):
    queue = scheduled(setup, lambda platform: SimpleNamespace(
        supports=setup.account.supports, paid=False, capabilities=setup.account.capabilities,
        get_profile=setup.account.get_profile, get_posts=setup.account.get_posts))
    assert queue.check_now(1) == "Done: 2 post(s) saved."
    assert queue._next_due() is None


def test_a_name_that_does_not_exist_is_marked(setup):
    from adapters.public_page import ProfileUnavailable

    def missing(username):
        raise ProfileUnavailable("No public TikTok profile found for a")

    queue = scheduled(setup, lambda platform: SimpleNamespace(get_profile=missing))
    with pytest.raises(ValueError, match="No public TikTok profile"):
        queue.check_now(1)
    assert setup.conn.execute("SELECT status FROM targets").fetchone()["status"] == "not_found"
