"""Re-check listings on a schedule. Alerts on new and on reappearance."""
import json
import time

from . import brokers, detect
from .http import Transport


def diff(identity_id, results):
    """results: list of (broker_id, status, score, evidence).

    Reappearance is the signal that matters: 'cleared' -> 'listed'.
    """
    prior = {r["broker_id"]: r for r in brokers.listings(identity_id)}
    new, back, gone = [], [], []
    for bid, status, score_value, ev in results:
        old = prior.get(bid, {}).get("status")
        if status in ("listed", "possible"):
            if old is None:
                new.append((bid, status, score_value))
            elif old in ("cleared", "unknown"):
                back.append((bid, status, score_value))
        elif status == "cleared" and old in ("listed", "possible"):
            gone.append(bid)
    return new, back, gone


def run(identity_id, ident, limit=None, workers=2, rate=1.0,
        transport=None, dry_run=False):
    t = transport or Transport()
    targets = brokers.all_brokers(searchable_only=True)
    if limit:
        targets = targets[:limit]
    results = []
    for i, b in enumerate(targets):
        if dry_run:
            print(f"  would check {b['name']}: "
                  f"{detect.build_url(b['search_url'], ident)}")
            continue
        status, score_value, ev = detect.check(b, ident, t)
        results.append((b["id"], status, score_value, ev))
        if not dry_run:
            brokers.mark(b["id"], identity_id, status, score_value, ev)
            brokers.log(b["id"], status, score_value, ev)
        time.sleep(1.0 / max(rate, 0.1))
    if dry_run:
        return [], [], []

    new, back, gone = diff(identity_id, results)
    names = {b["id"]: b["name"] for b in targets}
    for bid, status, sc in new:
        print(f"[new]       {names.get(bid)} ({status}, score {sc})")
    for bid, status, sc in back:
        print(f"[REAPPEARED] {names.get(bid)} ({status}, score {sc})")
    for bid in gone:
        print(f"[cleared]   {names.get(bid)}")
    blocked = sum(1 for r in results if r[1] == "blocked")
    print(f"\n{len(results)} checked, {len(new)} new, {len(back)} back, "
          f"{len(gone)} cleared, {blocked} blocked")
    return new, back, gone


def render(identity_id):
    rows = brokers.listings(identity_id)
    if not rows:
        print("no listings recorded")
        return
    for r in sorted(rows, key=lambda x: x["status"] != "listed"):
        print(f"  {r['status']:<9} {r['name']:<32} "
              f"score {r['score']:<3} {r['evidence'] or ''}")
        if r["optout_url"]:
            print(f"            opt out: {r['optout_url']}")
    print()
    for k, v in sorted(brokers.summary(identity_id).items()):
        print(f"  {k}: {v}")
