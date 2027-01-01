"""Run with: python -m pytest tests"""
import pytest

import claude_client
import credits
import insights
import sentiment
import seo_generator
import tools
from db import connect, init_db
from feature_error import FeatureError


@pytest.fixture
def conn(tmp_path):
    init_db(tmp_path / "test.db")
    conn = connect(tmp_path / "test.db")
    conn.execute("INSERT INTO targets (id, platform, username, added_at) VALUES (1, 'instagram', 'some.one', 'x')")
    conn.execute(
        "INSERT INTO profile_snapshots (target_id, platform, username, display_name, follower_count, is_private, "
        "captured_at) VALUES (1, 'instagram', 'some.one', '<b>Some</b></script>', 1234, 0, '2027-01-01')"
    )
    conn.executemany(
        "INSERT INTO posts (target_id, platform, post_id, caption, like_count, taken_at, first_seen_at, last_seen_at) "
        "VALUES (1, 'instagram', ?, 'Beach #Travel #sea', ?, ?, 'x', 'x')",
        [(f"p{n}", 100 if n < 10 else 50, f"2026-01-{n + 1:02}") for n in range(20)],
    )
    conn.executemany(
        "INSERT INTO comments (id, target_id, platform, post_id, comment_id, author_username, text) "
        "VALUES (?, 1, 'instagram', 'p1', ?, 'fan', 'nice')",
        [(1, "a"), (2, "b")],
    )
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def claude(monkeypatch):
    def reply(system, data, schema, effort):
        if "results" in schema["properties"]:
            return {"results": [{"id": c["id"], "sentiment": "positive"} for c in data["comments"]] + [{"id": 99, "sentiment": "negative"}]}
        return {name: f"about {name}" for name in schema["required"]}

    monkeypatch.setattr(claude_client, "ask_json", reply)


def test_insights_are_saved_and_charged_once(conn, claude):
    insights.generate_insights(conn, 1, ["persona", "mbti"])
    assert set(insights.get_insights(conn, 1)) == {"persona", "mbti"}
    assert credits.get_balance(conn) == 95


def test_failed_analysis_is_free(conn, monkeypatch):
    def fail(*args, **kwargs):
        raise FeatureError("down")

    monkeypatch.setattr(claude_client, "ask_json", fail)
    for action in (lambda: insights.generate_insights(conn, 1, ["persona"]), lambda: sentiment.analyze_comments(conn, 1)):
        with pytest.raises(FeatureError, match="down"):
            action()
    assert credits.get_balance(conn) == 100


def test_no_request_without_enough_credits(conn, monkeypatch):
    credits.get_balance(conn)
    credits._add(conn, -98, "insights")
    monkeypatch.setattr(claude_client, "ask_json", lambda *a, **k: pytest.fail("Claude was called"))
    with pytest.raises(FeatureError, match="Not enough credits"):
        insights.generate_insights(conn, 1, ["persona"])


def test_sentiment_skips_unknown_ids_and_finished_comments(conn, claude):
    assert sentiment.analyze_comments(conn, 1)["counts"] == {"positive": 2, "negative": 0, "neutral": 0}
    with pytest.raises(FeatureError, match="no new comments"):
        sentiment.analyze_comments(conn, 1)
    assert credits.get_balance(conn) == 98


def test_target_with_analysis_can_be_deleted(conn, claude):
    insights.generate_insights(conn, 1, ["persona"])
    sentiment.analyze_comments(conn, 1)
    conn.execute("DELETE FROM targets WHERE id = 1")
    assert conn.execute("SELECT COUNT(*) FROM comment_sentiment").fetchone()[0] == 0


def test_payment_is_credited_once(conn):
    assert credits.finish_checkout(conn, "cs_other", paid=True) == {"granted": 0}
    for _ in range(2):
        credits.start_checkout(conn, "starter", "cs_1")
        assert credits.open_checkouts(conn) == ["cs_1"]
        credits.finish_checkout(conn, "cs_1", paid=True)
    credits.start_checkout(conn, "pro", "cs_2")
    assert credits.finish_checkout(conn, "cs_2", paid=False) == {"granted": 0}
    assert credits.get_balance(conn) == 150


def test_public_page(conn, tmp_path):
    result = seo_generator.export_page(conn, 1, "https://example.com/", tmp_path)
    page = (tmp_path / "instagram" / "some.one" / "index.html").read_text(encoding="utf-8")
    assert result["path"].endswith("index.html")
    assert "1,234 followers" in page and "<b>Some" not in page and page.count("</script>") == 1
    assert "https://example.com/instagram/some.one/" in (tmp_path / "sitemap.xml").read_text()
    conn.execute("UPDATE profile_snapshots SET is_private = 1")
    with pytest.raises(FeatureError, match="private"):
        seo_generator.export_page(conn, 1, "", tmp_path)


def test_tools(conn):
    assert tools.check_reach(conn, 1)["change_percent"] == -50
    conn.execute("UPDATE posts SET like_count = 3 WHERE post_id = 'p1'")
    with pytest.raises(FeatureError, match="visible likes"):
        tools.check_reach(conn, 1)
    assert {"#travel", "#sea", "#wanderlust"} <= set(tools.suggest_hashtags(conn, "travel")["hashtags"])
