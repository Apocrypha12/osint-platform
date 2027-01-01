import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adapters import bypass_log  # noqa: E402
from adapters.instagram import InstagramAdapter  # noqa: E402
from db import connect, init_db  # noqa: E402
from models import Profile  # noqa: E402
from tracker import FollowerTracker  # noqa: E402


class FakeAdapter:
    def __init__(self, result):
        self.result = result

    def fetch_profile_status(self, username, disabled=None):
        return self.result


def profile(username="someone"):
    return Profile(
        platform="instagram", user_id="123", username=username, display_name="Some One",
        bio="", avatar_url="", follower_count=10, following_count=5, post_count=2, is_private=False,
    )


class BypassLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        init_db(self.db)
        self.conn = connect(self.db)
        self.conn.execute(
            "INSERT INTO targets (platform, username, added_at) VALUES ('instagram', 'alpha', '2027-01-01')"
        )
        self.conn.commit()
        self.target_id = self.conn.execute("SELECT id FROM targets WHERE username='alpha'").fetchone()[0]

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_log_and_health(self):
        attempts = [
            {"ok": False, "strategy": "web_profile_info", "http": 401},
            {"ok": True, "strategy": "mobile_api", "user": {}},
        ]
        bypass_log.log_attempts(self.conn, self.target_id, "alpha", attempts)
        health = {r["strategy"]: r for r in bypass_log.strategy_health(self.conn)}
        self.assertEqual(health["web_profile_info"]["wins"], 0)
        self.assertEqual(health["mobile_api"]["wins"], 1)
        self.assertEqual(bypass_log.last_success(self.conn, self.target_id)["strategy"], "mobile_api")

    def test_targets_with_bypass_info_shows_winner(self):
        bypass_log.log_attempts(self.conn, self.target_id, "alpha", [{"ok": True, "strategy": "a1"}])
        row = bypass_log.targets_with_bypass_info(self.conn)[0]
        self.assertEqual(row["bypass_strategy"], "a1")

    def test_web_json_mapping(self):
        adapter = InstagramAdapter(Path(self.tmp.name))
        p = adapter._profile_from_web_json(
            {"id": "77", "username": "alpha", "full_name": "A", "is_private": True,
             "edge_followed_by": {"count": 40}, "edge_follow": {"count": 3},
             "edge_owner_to_timeline_media": {"count": 9}},
            "alpha",
        )
        self.assertEqual((p.user_id, p.follower_count, p.following_count, p.post_count, p.is_private),
                         ("77", 40, 3, 9, True))


class TrackerStatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        init_db(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def status_of(self, username):
        conn = connect(self.db)
        row = conn.execute("SELECT status FROM targets WHERE username=?", (username,)).fetchone()
        conn.close()
        return row["status"] if row else None

    def test_restricted_logs_attempts_and_marks_status(self):
        attempts = [{"ok": False, "strategy": "web_profile_info", "http": 401}]
        adapter = FakeAdapter({"status": "restricted", "user": None, "attempts": attempts})
        with self.assertRaises(RuntimeError):
            FollowerTracker(self.db, adapter, "instagram", "beta").poll_profile()
        self.assertEqual(self.status_of("beta"), "restricted")
        conn = connect(self.db)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM bypass_attempts").fetchone()[0], 1)
        conn.close()

    def test_bypass_success_marks_active(self):
        adapter = FakeAdapter({"status": "ok", "user": profile("gamma"), "via_bypass": "a1",
                               "attempts": [{"ok": True, "strategy": "a1"}]})
        FollowerTracker(self.db, adapter, "instagram", "gamma").poll_profile()
        self.assertEqual(self.status_of("gamma"), "active")

    def test_error_does_not_change_status(self):
        adapter = FakeAdapter({"status": "error", "user": None, "error": "timeout", "attempts": []})
        with self.assertRaises(RuntimeError):
            FollowerTracker(self.db, adapter, "instagram", "delta").poll_profile()
        self.assertIsNone(self.status_of("delta"))


class PruneTests(BypassLogTests):
    def test_prune_disables_dead_strategy_and_reenable_restores_it(self):
        dead = [{"ok": False, "strategy": "embed", "http": 404}] * 20
        alive = [{"ok": True, "strategy": "a1"}] * 20
        bypass_log.log_attempts(self.conn, self.target_id, "alpha", dead + alive)
        self.assertEqual(bypass_log.prune_dead_strategies(self.conn), ["embed"])
        self.assertEqual(bypass_log.disabled_strategies(self.conn), {"embed"})
        bypass_log.reenable_strategy(self.conn, "embed")
        self.assertEqual(bypass_log.disabled_strategies(self.conn), set())

    def test_small_sample_is_not_pruned(self):
        bypass_log.log_attempts(self.conn, self.target_id, "alpha",
                                [{"ok": False, "strategy": "embed"}] * 5)
        self.assertEqual(bypass_log.prune_dead_strategies(self.conn), [])

    def test_health_entry_point_takes_db(self):
        bypass_log.log_attempts(self.conn, self.target_id, "alpha", [{"ok": True, "strategy": "a1"}])
        self.assertEqual(bypass_log.health(self.conn)[0]["strategy"], "a1")


class BypassDisabledTests(unittest.TestCase):
    def test_disabled_strategy_is_skipped(self):
        from adapters import instagram_bypass

        called = []

        def make(name):
            def fn(username, session=None):
                called.append(name)
                return {"ok": False, "strategy": name}
            return fn

        original = instagram_bypass.STRATEGY_MAP
        instagram_bypass.STRATEGY_MAP = {"web_profile_info": make("web_profile_info"), "a1": make("a1")}
        try:
            result = instagram_bypass.bypass("alpha", disabled={"web_profile_info"})
        finally:
            instagram_bypass.STRATEGY_MAP = original
        self.assertEqual(called, ["a1"])
        self.assertEqual([a["strategy"] for a in result["attempts"]], ["a1"])


class ReportSectionTests(BypassLogTests):
    def test_access_recovery_section_lists_winner(self):
        from report import _access_recovery

        bypass_log.log_attempts(self.conn, self.target_id, "alpha",
                                [{"ok": False, "strategy": "embed", "http": 404},
                                 {"ok": True, "strategy": "mobile_api"}])
        self.conn.close()
        html_out = _access_recovery(self.db, [{"id": self.target_id, "username": "alpha"}])
        self.assertIn("Recovered via <b>mobile_api</b>", html_out)
        self.conn = connect(self.db)


class StateAndSnapshotTests(BypassLogTests):
    def test_reenable_entry_point_takes_db_and_restores(self):
        bypass_log.log_attempts(self.conn, self.target_id, "alpha",
                                [{"ok": False, "strategy": "embed"}] * 20)
        bypass_log.prune_dead_strategies(self.conn)
        states = {s["strategy"]: s for s in bypass_log.state(self.conn)}
        self.assertEqual(states["embed"]["enabled"], 0)
        bypass_log.reenable(self.conn, "embed")
        self.assertEqual(bypass_log.disabled_strategies(self.conn), set())

    def test_snapshot_and_trend(self):
        bypass_log.log_attempts(self.conn, self.target_id, "alpha", [{"ok": True, "strategy": "a1"}])
        bypass_log.snapshot_health(self.conn)
        trend = bypass_log.health_trend(self.conn, "a1", days=1)
        self.assertEqual(len(trend), 1)
        self.assertEqual(trend[0]["pct"], 100.0)


class TrendAlertTests(BypassLogTests):
    def snapshot(self, strategy, pct, days_ago):
        from datetime import datetime, timedelta, timezone
        at = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
        bypass_log.ensure_schema(self.conn)
        self.conn.execute(
            "INSERT INTO bypass_health_snapshots (strategy, attempts, wins, pct, taken_at) VALUES (?, 10, ?, ?, ?)",
            (strategy, int(pct / 10), pct, at),
        )
        self.conn.commit()

    def test_trends_group_by_strategy(self):
        self.snapshot("a1", 50, 3)
        self.snapshot("a1", 60, 1)
        trends = bypass_log.health_trends(self.conn, days=30)
        self.assertEqual([p["pct"] for p in trends["a1"]], [50, 60])

    def test_week_over_week_flags_big_drop_only(self):
        self.snapshot("a1", 90, 10)
        self.snapshot("a1", 30, 2)
        self.snapshot("mobile_api", 50, 10)
        self.snapshot("mobile_api", 45, 2)
        alerts = bypass_log.week_over_week(self.conn)
        self.assertEqual([a["strategy"] for a in alerts], ["a1"])
        self.assertEqual(alerts[0]["drop"], 60.0)


if __name__ == "__main__":
    unittest.main()
