import db as database
from scripts.post_analysis import analyze


def make_db(tmp_path):
    path = tmp_path / "t.db"
    database.init_db(path)
    return database.connect(path)


def add_post(conn, post_id, caption, likes, comments, taken_at):
    conn.execute(
        """INSERT INTO posts (target_id, platform, post_id, caption, like_count, comment_count,
                              taken_at, first_seen_at, last_seen_at)
           VALUES (1, 'instagram', ?, ?, ?, ?, ?, 'x', 'x')""",
        [post_id, caption, likes, comments, taken_at],
    )


def test_summarizes_posts_for_one_target(tmp_path):
    conn = make_db(tmp_path)
    conn.execute("INSERT INTO targets (id, platform, username, added_at) VALUES (1, 'instagram', 'a', 'x')")
    add_post(conn, "p1", "Sunrise #Travel #beach", 10, 2, "2026-01-05T09:30:00+00:00")
    add_post(conn, "p2", "#travel again", 5, 1, "2026-01-07T09:45:00+00:00")
    add_post(conn, "p3", None, None, None, "2026-01-08T21:00:00+00:00")

    result = analyze(conn, 1)

    assert result["posts"] == 3
    assert result["with_caption"] == 2
    assert result["likes"] == 15
    assert result["comments"] == 3
    assert result["hashtags"][0] == {"tag": "#travel", "count": 2}
    assert result["by_weekday"]["Mon"] == 1
    assert result["by_hour"]["09"] == 2
    assert result["first_post"] == "2026-01-05"
    assert result["last_post"] == "2026-01-08"
    assert result["avg_days_between_posts"] == 1.7


def test_empty_target_has_no_dates(tmp_path):
    conn = make_db(tmp_path)
    result = analyze(conn, 99)
    assert result["posts"] == 0
    assert result["first_post"] is None
    assert result["avg_days_between_posts"] is None
