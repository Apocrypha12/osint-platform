# seed_targets.py — Complete seeding with priority + stagger
import argparse
from datetime import timedelta
from pathlib import Path

from db import connect, init_db, utcnow_iso, _now, _iso
from scheduler import SerialScheduler
from registry import get_adapter

SEEDS = {
    "instagram": [
        "cristiano", "leomessi", "selenagomez", "kyliejenner", "therock",
        "arianagrande", "kimkardashian", "beyonce", "natgeo", "nasa",
        "neymarjr", "justinbieber", "taylorswift", "instagram", "zendaya",
        "billieeilish", "shakira", "jlo", "vancityreynolds", "chrishemsworth",
        "robertdowneyjr", "tomholland2013", "emmawatson", "leonardodicaprio",
        "priyankachopra", "deepikapadukone", "virat.kohli", "shraddhakapoor",
        "anirudh_giri", "iambharatthakur",
    ],
    "tiktok": [
        "tiktok", "khaby.lame", "charlidamelio", "bellapoarch", "addisonre",
        "zachking", "spencerx", "willsmith", "jlo", "therock",
        "billieeilish", "selenagomez", "cristiano", "leomessi", "neymarjr",
        "daviddobrik", "lorengray", "riyaz.14", "mrbeast", "gordonramsay",
        "dwaynejohnson", "kyliejenner", "arianagrande", "taylorswift",
        "justinbieber", "shakira", "zendaya", "emmawatson", "nasa", "natgeo",
    ],
    "threads": [
        "zuck", "instagram", "mosseri", "natgeo", "nasa",
        "cristiano", "leomessi", "selenagomez", "kyliejenner", "therock",
        "arianagrande", "kimkardashian", "beyonce", "neymarjr", "justinbieber",
        "taylorswift", "zendaya", "billieeilish", "shakira", "jlo",
        "vancityreynolds", "chrishemsworth", "robertdowneyjr", "tomholland2013",
        "emmawatson", "leonardodicaprio", "priyankachopra", "deepikapadukone",
        "virat.kohli", "shraddhakapoor",
    ],
    "snapchat": [
        "kyliejenner", "kimkardashian", "kendalljenner", "therock", "selenagomez",
        "arianagrande", "beyonce", "cristiano", "leomessi", "neymarjr",
        "justinbieber", "taylorswift", "zendaya", "billieeilish", "shakira",
        "jlo", "vancityreynolds", "chrishemsworth", "robertdowneyjr", "tomholland2013",
        "emmawatson", "leonardodicaprio", "priyankachopra", "deepikapadukone",
        "virat.kohli", "shraddhakapoor", "nasa", "natgeo", "instagram", "tiktok",
    ],
    "facebook": [
        "cristiano", "leomessi", "selenagomez", "kyliejenner", "therock",
        "arianagrande", "kimkardashian", "beyonce", "natgeo", "nasa",
        "neymarjr", "justinbieber", "taylorswift", "instagram", "zendaya",
        "billieeilish", "shakira", "jlo", "vancityreynolds", "chrishemsworth",
        "robertdowneyjr", "tomholland2013", "emmawatson", "leonardodicaprio",
        "priyankachopra", "deepikapadukone", "virat.kohli", "shraddhakapoor",
        "tiktok", "snapchat",
    ],
    "reddit": [
        "spez", "kn0thing", "AlexisOhanian", "thisisbillgates", "BarackObama",
        "sundarpichai", "elonmusk", "jack", "POTUS", "NASA",
        "NatGeo", "instagram", "tiktok", "snapchat", "facebook",
        "cristiano", "leomessi", "selenagomez", "kyliejenner", "therock",
        "arianagrande", "kimkardashian", "beyonce", "neymarjr", "justinbieber",
        "taylorswift", "zendaya", "billieeilish", "shakira", "jlo",
    ],
    "x": [
        "jack", "elonmusk", "BarackObama", "realDonaldTrump", "BillGates",
        "sundarpichai", "satyanadella", "tim_cook", "JeffBezos", "warrenbuffett",
        "cristiano", "leomessi", "selenagomez", "kyliejenner", "therock",
        "arianagrande", "kimkardashian", "beyonce", "neymarjr", "justinbieber",
        "taylorswift", "zendaya", "billieeilish", "shakira", "jlo",
        "NASA", "NatGeo", "instagram", "tiktok", "snapchat",
    ],
}

PLATFORM_PRIORITY = {
    "instagram": 10,
    "tiktok": 8,
    "threads": 6,
    "snapchat": 5,
    "facebook": 4,
    "reddit": 3,
    "x": 2,
}


def stagger_next_due(db_path: Path) -> int:
    """Spread next_due_at across each target's interval."""
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT target_id, interval_hours FROM target_schedule "
            "ORDER BY target_id"
        ).fetchall()
        n = len(rows)
        if n == 0:
            return 0

        for i, r in enumerate(rows):
            offset = (i / n) * r["interval_hours"] * 3600
            due = _now() + timedelta(seconds=offset)
            conn.execute(
                "UPDATE target_schedule SET next_due_at=? WHERE target_id=?",
                (_iso(due), r["target_id"]),
            )
        conn.commit()
        return n
    finally:
        conn.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="Seed targets for OSINT platform"
    )
    ap.add_argument("--db", default="osint.db", help="Database path")
    ap.add_argument("--platform", default=None, help="Single platform to seed")
    ap.add_argument("--stagger", action="store_true",
                    help="Spread next_due_at across interval")
    args = ap.parse_args()

    db = Path(args.db)
    init_db(db)

    sched = SerialScheduler(
        db,
        lambda p, c: get_adapter(p, Path("sessions"), {"client": c})
    )

    platforms = [args.platform] if args.platform else list(SEEDS)
    total = 0
    for p in platforms:
        for u in SEEDS[p]:
            sched.add_target(p, u, priority=PLATFORM_PRIORITY.get(p, 0))
            total += 1
        print(f"{p}: {len(SEEDS[p])} targets")

    print(f"\nTotal: {total} targets seeded")

    if args.stagger:
        n = stagger_next_due(db)
        print(f"Staggered {n} targets across intervals")
