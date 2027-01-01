"""What a target's saved posts show: hashtags, when they post, and engagement totals."""
import re
from collections import Counter
from datetime import datetime, timezone

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HASHTAG = re.compile(r"#\w+")


def analyze(db, target_id: int) -> dict:
    rows = db.execute(
        "SELECT caption, like_count, comment_count, taken_at FROM posts WHERE target_id = ?",
        [target_id],
    ).fetchall()
    tags = Counter()
    by_weekday = dict.fromkeys(WEEKDAYS, 0)
    by_hour = {f"{h:02d}": 0 for h in range(24)}
    times = []
    for row in rows:
        tags.update(t.lower() for t in HASHTAG.findall(row["caption"] or ""))
        if row["taken_at"]:
            when = datetime.fromisoformat(row["taken_at"].replace("Z", "+00:00")).astimezone(timezone.utc)
            times.append(when)
            by_weekday[WEEKDAYS[when.weekday()]] += 1
            by_hour[f"{when.hour:02d}"] += 1
    times.sort()
    gaps = [(b - a).total_seconds() / 86400 for a, b in zip(times, times[1:])]
    return {
        "posts": len(rows),
        "with_caption": sum(1 for r in rows if r["caption"]),
        "likes": sum(r["like_count"] or 0 for r in rows),
        "comments": sum(r["comment_count"] or 0 for r in rows),
        "hashtags": [{"tag": tag, "count": n} for tag, n in tags.most_common(20)],
        "timezone": "UTC",
        "by_weekday": by_weekday,
        "by_hour": by_hour,
        "first_post": times[0].strftime("%Y-%m-%d") if times else None,
        "last_post": times[-1].strftime("%Y-%m-%d") if times else None,
        "avg_days_between_posts": round(sum(gaps) / len(gaps), 1) if gaps else None,
    }
