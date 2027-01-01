"""Insights, sentiment, credits, public pages and hashtag tools."""
import json

import pytest

import credits
import insights
import sentiment
import seo_generator
from db import connect, init_db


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


def fake_sentiment(prompt, schema):
    comments = json.loads(prompt[prompt.index("["):])
    return json.dumps({"results": [
        *({"id": c["id"], "sentiment": "positive", "confidence": 0.9} for c in comments),
        {"id": 99, "sentiment": "negative", "confidence": 0.9},
    ]})


def test_insights_are_saved_and_later_ones_keep_the_rest(conn, monkeypatch):
    monkeypatch.setattr(insights, "ask", lambda prompt: "an answer")
    insights.generate_insights(conn, 1, ["persona", "mbti"])
    insights.refresh_module(conn, 1, "location")
    assert set(insights.get_insights(conn, 1)) == {"persona", "mbti", "location"}


def test_a_failed_insight_saves_nothing(conn, monkeypatch):
    def fail(prompt):
        raise ValueError("down")

    monkeypatch.setattr(insights, "ask", fail)
    with pytest.raises(ValueError, match="down"):
        insights.generate_insights(conn, 1, ["persona"])
    assert insights.get_insights(conn, 1) is None


def test_unknown_insight_is_refused_before_asking(conn, monkeypatch):
    monkeypatch.setattr(insights, "ask", lambda prompt: pytest.fail("Claude was called"))
    with pytest.raises(ValueError, match="Unknown insight"):
        insights.generate_insights(conn, 1, ["horoscope"])


def test_sentiment_skips_unknown_ids_and_finished_comments(conn, monkeypatch):
    monkeypatch.setattr(sentiment, "ask", fake_sentiment)
    assert sentiment.batch_analyze_comments(conn, 1) == {"positive": 2, "negative": 0, "neutral": 0, "analyzed": 2}
    assert sentiment.get_sentiment_stats(conn, 1)["positive"]["count"] == 2
    with pytest.raises(ValueError, match="no new comments"):
        sentiment.batch_analyze_comments(conn, 1)


def test_target_with_analysis_can_be_deleted(conn, monkeypatch):
    monkeypatch.setattr(insights, "ask", lambda prompt: "an answer")
    monkeypatch.setattr(sentiment, "ask", fake_sentiment)
    insights.generate_insights(conn, 1, ["persona"])
    sentiment.batch_analyze_comments(conn, 1)
    conn.execute("DELETE FROM targets WHERE id = 1")
    assert conn.execute("SELECT COUNT(*) FROM comment_sentiment").fetchone()[0] == 0


def test_credits_are_charged_refunded_and_never_go_below_zero(conn):
    user = credits.sign_in(conn, " Me@Example.com ")["id"]
    assert credits.sign_in(conn, "me@example.com")["id"] == user
    cost = credits.deduct_credits(conn, user, "insights:generate")
    assert credits.get_user_credits(conn, user) == 95
    credits.refund_credits(conn, user, cost, "insights:generate")
    assert credits.get_user_credits(conn, user) == 100
    conn.execute("UPDATE user_credits SET credits_balance = 1")
    conn.commit()
    with pytest.raises(ValueError, match="INSUFFICIENT_CREDITS"):
        credits.deduct_credits(conn, user, "insights:generate")
    assert credits.get_user_credits(conn, user) == 1
    assert len(credits.get_transaction_history(conn, user)) == 2


def test_a_purchase_is_credited_once(conn):
    user = credits.sign_in(conn, "me@example.com")["id"]
    assert credits.grant_purchase(conn, user, "starter", "cs_1") == {"granted": 50, "duplicate": False}
    assert credits.grant_purchase(conn, user, "starter", "cs_1") == {"granted": 0, "duplicate": True}
    assert credits.get_user_credits(conn, user) == 150


def test_public_page_escapes_names(conn):
    conn.execute("UPDATE posts SET caption = '<script>alert(1)</script>' WHERE post_id = 'p1'")
    seo_generator.generate_seo_pages_for_target(conn, 1)
    assert len(seo_generator.list_all_pages(conn)) == len(seo_generator.PAGE_TYPES)
    page = seo_generator.render_page(conn, "/instagram/some.one/posts")
    assert "<script>alert" not in page
    assert "<b>Some" not in seo_generator.render_page(conn, "/instagram/some.one/profile")


def test_hashtags_include_ones_used_with_the_keyword(conn):
    assert {"#travel", "#sea"} <= set(seo_generator.generate_hashtag_suggestions(conn, "travel")["hashtags"])


def test_reach_check_reports_a_drop_in_likes(conn):
    result = seo_generator.check_shadowban(conn, "some.one")
    assert (result["change_percent"], result["risk"]) == (-50, "Medium")
