"""Run with: python -m pytest tests/test_feature_repair.py"""
import json
import sqlite3

import pytest

import credits
import insights
import sentiment
import seo_generator
from db import connect, init_db


@pytest.fixture
def db(tmp_path):
    init_db(tmp_path / "t.db")
    conn = connect(tmp_path / "t.db")
    conn.execute("INSERT INTO targets (id, platform, username, added_at) VALUES (1, 'instagram', 'some.one', 'x')")
    conn.execute(
        "INSERT INTO profile_snapshots (target_id, platform, username, display_name, bio, follower_count, is_private, captured_at)"
        " VALUES (1, 'instagram', 'some.one', '</script><b>x</b>', '<i>bio</i>', 1234, 0, '2027-01-01T00')"
    )
    conn.executemany(
        "INSERT INTO posts (target_id, platform, post_id, url, caption, like_count, comment_count, taken_at, first_seen_at, last_seen_at)"
        " VALUES (1, 'instagram', ?, 'u', 'Hi #Travel #sea', ?, 1, ?, 'x', 'x')",
        [(f"p{n}", 100 if n < 10 else 30, f"2026-01-{n + 1:02}") for n in range(20)],
    )
    conn.executemany(
        "INSERT INTO comments (id, target_id, platform, post_id, comment_id, author_username, text, like_count)"
        " VALUES (?, 1, 'instagram', 'p1', ?, 'fan', 'nice', 2)", [(1, "a"), (2, "b")],
    )
    conn.commit()
    yield conn
    conn.close()


def test_insights_save_refresh_and_fail(db, monkeypatch):
    assert insights.get_insights(db, 1) is None
    monkeypatch.setattr(insights, "ask", lambda prompt: "one")
    assert len(insights.generate_insights(db, 1)) == 9
    monkeypatch.setattr(insights, "ask", lambda prompt: "two")
    insights.refresh_module(db, 1, "mbti")
    saved = insights.get_insights(db, 1)
    assert saved["mbti"] == "two" and saved["persona"] == "one" and len(saved) == 9

    def fail(prompt):
        raise ValueError("down")
    monkeypatch.setattr(insights, "ask", fail)
    with pytest.raises(ValueError, match="down"):
        insights.generate_insights(db, 1)
    assert insights.get_insights(db, 1) == saved


def test_sentiment_and_target_delete(db, monkeypatch):
    reply = {"results": [{"id": i, "sentiment": "positive", "confidence": 0.9} for i in (1, 2, 2, 99)]}
    monkeypatch.setattr(sentiment, "ask", lambda *a: json.dumps(reply))
    assert sentiment.batch_analyze_comments(db, 1)["analyzed"] == 2
    assert sentiment.get_sentiment_stats(db, 1)["positive"]["count"] == 2
    assert sentiment.get_top_commenters(db, 1) == [
        {"username": "fan", "comment_count": 2, "total_likes_received": 4, "avg_sentiment": 1}]
    with pytest.raises(ValueError, match="no new comments"):
        sentiment.batch_analyze_comments(db, 1)
    db.execute("DELETE FROM targets WHERE id = 1")
    assert db.execute("SELECT COUNT(*) FROM comment_sentiment").fetchone()[0] == 0


def test_credits(db):
    user = credits.sign_in(db, " A@b.co ")["id"]
    assert credits.sign_in(db, "a@b.co")["id"] == user
    assert credits.deduct_credits(db, user, "insights:generate") == 5
    credits.refund_credits(db, user, 5, "insights:generate")
    assert credits.get_user_credits(db, user) == 100
    assert credits.grant_purchase(db, user, "starter", "cs_1")["granted"] == 50
    assert credits.grant_purchase(db, user, "starter", "cs_1") == {"granted": 0, "duplicate": True}
    assert credits.get_user_credits(db, user) == 150
    db.execute("UPDATE user_credits SET credits_balance = 1")
    db.commit()
    with pytest.raises(ValueError, match="INSUFFICIENT"):
        credits.deduct_credits(db, user, "sentiment:analyze")
    assert credits.get_user_credits(db, user) == 1
    assert len(credits.get_transaction_history(db, user)) == 3
    with pytest.raises(ValueError, match="LOGIN_REQUIRED"):
        credits.deduct_credits(db, 99, "sentiment:analyze")
    with pytest.raises(sqlite3.IntegrityError):
        credits.grant_purchase(db, 99, "starter", "cs_2")


def test_seo_and_tools(db):
    pages = seo_generator.generate_seo_pages_for_target(db, 1)
    seo_generator.generate_seo_pages_for_target(db, 1)
    assert len(seo_generator.list_all_pages(db)) == 3
    for page in pages.values():
        html = seo_generator.render_page(db, page["slug"])
        assert html.count("</script>") == 1 and "<b>x" not in html and "<i>bio" not in html
    assert "100 likes" in seo_generator.render_page(db, pages["posts"]["slug"])
    assert seo_generator.generate_hashtag_suggestions(db, "travel")["hashtags"][-1] == "#sea"
    assert seo_generator.check_shadowban(db, "@Some.One")["risk"] == "High"
    db.execute("UPDATE profile_snapshots SET is_private = 1")
    assert len(seo_generator.generate_seo_pages_for_target(db, 1)) == 3
