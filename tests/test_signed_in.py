import db as database
from scripts import reprobe_restricted


def test_signed_in_profile_is_saved_and_marks_target_active(tmp_path, monkeypatch):
    path = tmp_path / "t.db"
    database.init_db(path)
    conn = database.connect(path)
    conn.execute("INSERT INTO targets (platform, username, status, added_at) VALUES ('instagram','a','restricted','x')")
    conn.commit()
    monkeypatch.setattr(reprobe_restricted, "DB", path)

    user = {"id": "7", "full_name": "A", "profile_pic_url": "https://x.cdninstagram.com/a.jpg",
            "edge_followed_by": {"count": 5}, "edge_follow": {"count": 6},
            "edge_owner_to_timeline_media": {"count": 8}}
    assert reprobe_restricted.save_signed_in(conn, 1, user) == {"ok": True}

    assert conn.execute("SELECT status FROM targets").fetchone()["status"] == "active"
    row = conn.execute("SELECT * FROM profile_snapshots").fetchone()
    assert (row["follower_count"], row["following_count"], row["post_count"]) == (5, 6, 8)
    assert row["avatar_url"].endswith("a.jpg")
    assert conn.execute("SELECT strategy, ok FROM bypass_attempts").fetchone()[:] == ("signed_in", 1)
