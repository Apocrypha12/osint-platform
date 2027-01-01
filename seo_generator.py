"""Generate SEO pages and public tool assets."""
import base64
import html
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path
from statistics import median

import requests

from db import utcnow_iso

SITE = os.environ.get("SEO_SITE", "").rstrip("/")
PAGE_TYPES = ("profile", "posts", "followers")
# Instagram reports 3 likes, or a negative number, when an account hides its like counts.
HIDDEN_LIKES = 3
SHADOWBAN_SAMPLE = 10

HASHTAG_CATEGORIES = {
    "engagement": ["#followback", "#like4like", "#likeforlikes", "#shareforshare", "#instadaily"],
    "lifestyle": ["#lifestyle", "#dailylife", "#ootd", "#instagood", "#photooftheday"],
    "content": ["#content", "#contentcreator", "#creator", "#creatoreconomy", "#digitalcreator"],
    "fashion": ["#fashion", "#style", "#ootd", "#fashionblogger", "#instastyle"],
    "beauty": ["#beauty", "#skincare", "#makeup", "#beautyblogger", "#beautytips"],
    "travel": ["#travel", "#wanderlust", "#travelgram", "#instatravel", "#traveladdict"],
    "fitness": ["#fitness", "#gym", "#workout", "#fitlife", "#bodygoals"],
    "food": ["#food", "#foodie", "#foodporn", "#instafood", "#foodstagram"],
    "music": ["#music", "#musician", "#artist", "#spotify", "#musiclover"],
    "business": ["#business", "#entrepreneur", "#startup", "#hustle", "#businessowner"],
}

def generate_hashtag_suggestions(db, category: str) -> dict:
    """Hashtags of a category, or the ones saved posts use together with a keyword."""
    word = re.sub(r"\W", "", category).lower()
    if not word:
        raise ValueError("Enter a category or keyword.")
    hashtags = dict.fromkeys(HASHTAG_CATEGORIES.get(word, [f"#{word}"]))
    for row in db.execute("SELECT caption FROM posts WHERE caption IS NOT NULL"):
        tags = [tag.lower() for tag in re.findall(r"#\w+", row["caption"])]
        if f"#{word}" in tags:
            hashtags.update(dict.fromkeys(tags))
    return {"category": word, "hashtags": list(hashtags)[:30], "categories": list(HASHTAG_CATEGORIES)}

def generate_seo_page_title(username: str, page_type: str, platform: str) -> str:
    """Generate SEO-optimized title for a page."""
    titles = {
        "profile": f"{username} {platform.title()} Profile - OSINT Platform",
        "posts": f"{username} {platform.title()} Posts & Content",
        "followers": f"{username} Followers - {platform.title()}",
    }
    return titles[page_type]

def generate_seo_page_description(username: str, page_type: str, platform: str, stats: dict) -> str:
    """Generate SEO-optimized description."""
    def count(name, label):
        return "" if stats[name] is None else f" {stats[name]:,} {label}."

    descriptions = {
        "profile": f"View {username}'s {platform.title()} profile.{count('follower_count', 'followers')}{count('post_count', 'posts')}",
        "posts": f"Browse {username}'s {platform.title()} posts with dates and engagement metrics.{count('post_count', 'posts')}",
        "followers": f"Follower count of {username} on {platform.title()} over time.{count('follower_count', 'followers')}",
    }
    return descriptions[page_type]

def _latest_profile(db, target_id: int):
    return db.execute(
        "SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC LIMIT 1", [target_id]
    ).fetchone()

def _require_profile(profile, username: str) -> None:
    if not profile:
        raise ValueError(f"No data for {username} yet. Run the scheduler first.")

def generate_seo_pages_for_target(db, target_id: int) -> dict:
    """Create or update the SEO page records of a target."""
    target = db.execute("SELECT platform, username FROM targets WHERE id = ?", [target_id]).fetchone()
    if not target:
        raise ValueError("This target no longer exists.")
    platform, username = target["platform"], target["username"]
    if not re.fullmatch(r"[\w-][\w.-]*", username):
        raise ValueError(f"{username} cannot be used in a page address.")
    profile = _latest_profile(db, target_id)
    _require_profile(profile, username)

    pages = {}
    for page_type in PAGE_TYPES:
        page = {
            "slug": f"/{platform}/{username}/{page_type}",
            "title": generate_seo_page_title(username, page_type, platform),
            "description": generate_seo_page_description(username, page_type, platform, profile),
        }
        db.execute(
            """
            INSERT OR REPLACE INTO seo_pages
            (target_id, page_type, slug, title, description, generated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [target_id, page_type, page["slug"], page["title"], page["description"], utcnow_iso()]
        )
        pages[page_type] = page
    db.commit()
    return pages

def list_all_pages(db) -> list:
    return [dict(row) for row in db.execute("SELECT slug, title, description, generated_at FROM seo_pages ORDER BY slug")]

def _page_body(db, page, profile) -> str:
    if page["page_type"] == "posts":
        rows = db.execute(
            "SELECT url, caption, like_count, comment_count, taken_at FROM posts WHERE target_id = ? ORDER BY taken_at DESC LIMIT 50",
            [page["target_id"]]
        ).fetchall()
        items = []
        for row in rows:
            facts = [(row["taken_at"] or "")[:10]]
            if (row["like_count"] or 0) > HIDDEN_LIKES:
                facts.append(f"{row['like_count']:,} likes")
            if row["comment_count"] is not None:
                facts.append(f"{row['comment_count']:,} comments")
            link = html.escape(row["url"] or "")
            items.append(f'<li><a href="{link}">{html.escape(row["caption"] or "Post")}</a><br>{" - ".join(facts)}</li>')
        return f"<ul>{''.join(items)}</ul>" if items else "<p>No posts saved yet.</p>"

    if page["page_type"] == "followers":
        rows = db.execute(
            """SELECT substr(captured_at, 1, 10) AS day, follower_count, MAX(captured_at) FROM profile_snapshots
               WHERE target_id = ? AND follower_count IS NOT NULL GROUP BY day ORDER BY day DESC""",
            [page["target_id"]]
        ).fetchall()
        cells = "".join(f"<tr><td>{row['day']}</td><td>{row['follower_count']:,}</td></tr>" for row in rows)
        return f"<table><tr><th>Date</th><th>Followers</th></tr>{cells}</table>"

    return f"<p>{html.escape(profile['display_name'] or '')}</p><p>{html.escape(profile['bio'] or '')}</p>"

def render_page(db, slug: str) -> str:
    """Return the complete HTML document of a page."""
    page = db.execute(
        "SELECT p.*, t.platform, t.username FROM seo_pages p JOIN targets t ON t.id = p.target_id WHERE slug = ?", [slug]
    ).fetchone()
    if not page:
        raise ValueError(f"No page at {slug}")
    profile = _latest_profile(db, page["target_id"])
    _require_profile(profile, page["username"])

    title, description = html.escape(page["title"]), html.escape(page["description"])
    url = html.escape(f"{SITE}{slug}/")
    data = json.dumps({
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "url": f"{SITE}{slug}/",
        "name": page["title"],
        "mainEntity": {"@type": "Person", "name": profile["display_name"] or page["username"], "alternateName": page["username"]},
    }).replace("<", "\\u003c")
    links = " | ".join(
        f'<a href="{html.escape(row["slug"])}/">{row["page_type"].title()}</a>'
        for row in db.execute("SELECT slug, page_type FROM seo_pages WHERE target_id = ? ORDER BY id", [page["target_id"]])
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{url}">
<script type="application/ld+json">{data}</script>
<style>body{{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem;line-height:1.5}}li{{margin-bottom:1rem}}td,th{{padding:.25rem 1rem .25rem 0;text-align:left}}</style>
</head>
<body>
<h1>{title}</h1>
<nav>{links}</nav>
<p>{description}</p>
{_page_body(db, page, profile)}
</body>
</html>
"""

def _live_posts(username: str, limit: int) -> list:
    from registry import get_adapter

    name = username.strip().lstrip("@")
    if not re.fullmatch(r"[\w.]{1,30}", name):
        raise ValueError("Enter an Instagram username.")
    adapter = get_adapter("instagram", Path(__file__).parent / "sessions", {})
    try:
        return list(islice(adapter.get_posts(adapter.get_profile(name)), limit))
    except Exception as error:
        raise ValueError(str(error))

def _picture(post) -> str | None:
    """The post's picture as a data address, because Instagram blocks its pictures on other pages."""
    try:
        response = requests.get(post.cover_url, timeout=30)
        response.raise_for_status()
    except requests.RequestException:
        return None
    return "data:image/jpeg;base64," + base64.b64encode(response.content).decode()

def post_viewer(username: str) -> list:
    """The newest public posts of an Instagram account."""
    posts = _live_posts(username, 6)
    with ThreadPoolExecutor(max_workers=6) as pool:
        pictures = list(pool.map(_picture, posts))
    return [
        {
            "url": post.url,
            "shortcode": post.post_id,
            "caption": post.caption,
            "taken_at": post.taken_at.isoformat(),
            "likes": post.like_count,
            "comments": post.comment_count,
            "picture": picture,
        }
        for post, picture in zip(posts, pictures)
    ]

def check_shadowban(db, username: str) -> dict:
    """Estimate the risk from a drop in likes. Instagram publishes no shadowban status."""
    wanted = SHADOWBAN_SAMPLE * 2
    likes = [
        row["like_count"]
        for row in db.execute(
            """SELECT p.like_count FROM posts p JOIN targets t ON t.id = p.target_id
               WHERE t.platform = 'instagram' AND t.username = ? COLLATE NOCASE AND p.like_count > ?
               ORDER BY p.taken_at DESC LIMIT ?""",
            [username.strip().lstrip("@"), HIDDEN_LIKES, wanted]
        )
    ]
    if len(likes) < wanted:
        posts = sorted(_live_posts(username, wanted), key=lambda post: post.taken_at, reverse=True)
        likes = [post.like_count for post in posts if (post.like_count or 0) > HIDDEN_LIKES]
    if len(likes) < wanted:
        raise ValueError(f"This check needs {wanted} posts with visible likes, and only {len(likes)} were found.")

    recent, before = median(likes[:SHADOWBAN_SAMPLE]), median(likes[SHADOWBAN_SAMPLE:])
    change = round((recent - before) / before * 100)
    return {
        "risk": "High" if change <= -60 else "Medium" if change <= -30 else "Low",
        "recent_likes": recent,
        "earlier_likes": before,
        "change_percent": change,
        "note": f"Estimate from likes on the newest {SHADOWBAN_SAMPLE} posts against the {SHADOWBAN_SAMPLE} before them. "
                "Instagram does not publish shadowban status.",
    }
