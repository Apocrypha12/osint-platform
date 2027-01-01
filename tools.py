"""Free tools. They use no credits and no Claude calls."""
import re
from itertools import islice
from pathlib import Path
from statistics import median

from feature_error import FeatureError

HASHTAGS = {
    "lifestyle": ["#lifestyle", "#dailylife", "#ootd", "#instagood", "#photooftheday"],
    "creator": ["#content", "#contentcreator", "#creator", "#creatoreconomy", "#digitalcreator"],
    "fashion": ["#fashion", "#style", "#ootd", "#fashionblogger", "#instastyle"],
    "beauty": ["#beauty", "#skincare", "#makeup", "#beautyblogger", "#beautytips"],
    "travel": ["#travel", "#wanderlust", "#travelgram", "#instatravel", "#traveladdict"],
    "fitness": ["#fitness", "#gym", "#workout", "#fitlife", "#training"],
    "food": ["#food", "#foodie", "#homecooking", "#instafood", "#foodstagram"],
    "music": ["#music", "#musician", "#artist", "#newmusic", "#musiclover"],
    "business": ["#business", "#entrepreneur", "#startup", "#smallbusiness", "#businessowner"],
}
GROUP_SIZE = 10
# Instagram reports 3 likes, or a negative number, when an account hides its like counts.
HIDDEN_LIKES = 3


def suggest_hashtags(conn, keyword: str) -> dict:
    """The topic's list, plus tags used next to the keyword in saved posts."""
    word = re.sub(r"\W", "", keyword).lower()
    if not word:
        raise FeatureError("Enter a topic.")
    found = {f"#{word}": None, **dict.fromkeys(HASHTAGS.get(word, []))}
    for row in conn.execute("SELECT caption FROM posts WHERE caption IS NOT NULL"):
        if word in row["caption"].lower():
            found.update(dict.fromkeys(tag.lower() for tag in re.findall(r"#\w+", row["caption"])))
    return {"hashtags": list(found)[:30], "topics": list(HASHTAGS)}


def recent_posts(conn, username: str) -> dict:
    from registry import get_adapter

    name = username.strip().lstrip("@")
    if not re.fullmatch(r"[\w.]{1,30}", name):
        raise FeatureError("Enter an Instagram username.")
    adapter = get_adapter("instagram", Path(__file__).parent / "sessions", {})
    try:
        posts = list(islice(adapter.get_posts(adapter.get_profile(name)), 6))
    except Exception as error:
        raise FeatureError(f"Instagram did not show this account to signed-out visitors: {error}")
    return {
        "posts": [
            {"url": p.url, "caption": p.caption, "date": p.taken_at.isoformat()}
            for p in posts
        ]
    }


def check_reach(conn, target_id: int) -> dict:
    """Compare likes on the newest posts with the ones before. Instagram publishes no shadowban status."""
    likes = [
        row["like_count"]
        for row in conn.execute(
            "SELECT like_count FROM posts WHERE target_id = ? AND like_count > ? "
            "ORDER BY taken_at DESC LIMIT ?",
            (target_id, HIDDEN_LIKES, GROUP_SIZE * 2),
        )
    ]
    if len(likes) < GROUP_SIZE * 2:
        raise FeatureError(
            f"This needs {GROUP_SIZE * 2} saved posts with visible likes, and there are {len(likes)}. "
            "Open the account's profile and get its posts first."
        )
    recent, before = median(likes[:GROUP_SIZE]), median(likes[GROUP_SIZE:])
    change = round((recent - before) / before * 100) if before else None
    return {"recent": recent, "before": before, "change_percent": change, "group_size": GROUP_SIZE}
