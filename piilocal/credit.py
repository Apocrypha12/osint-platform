"""Score log. There is no free FICO API — this records readings and tracks delta."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

MODELS = ("fico8", "fico9", "fico10", "fico_bankcard8", "fico_bankcard9",
          "fico_auto8", "fico_auto9", "vantage3", "vantage4")
BUREAUS = ("equifax", "experian", "transunion")
BANDS = ((800, "exceptional"), (740, "very good"), (670, "good"),
         (580, "fair"), (300, "poor"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS reading(
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, score INTEGER NOT NULL,
  model TEXT NOT NULL, bureau TEXT NOT NULL, source TEXT,
  note TEXT, UNIQUE(at, model, bureau));
"""


def _path():
    return os.environ.get("PII_DB", "pii.sqlite3")


@contextmanager
def db():
    c = sqlite3.connect(_path())
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with db() as c:
        c.executescript(SCHEMA)


def band(score_value):
    for floor, name in BANDS:
        if score_value >= floor:
            return name
    return "poor"


def record(score_value, model, bureau, source="manual", note="", at=None):
    if not 300 <= score_value <= 850:
        raise ValueError("score out of range")
    if model not in MODELS:
        raise ValueError(f"model must be one of {MODELS}")
    if bureau not in BUREAUS:
        raise ValueError(f"bureau must be one of {BUREAUS}")
    stamp = at or datetime.now(timezone.utc).date().isoformat()
    with db() as c:
        c.execute("INSERT OR REPLACE INTO reading(at,score,model,bureau,"
                  "source,note) VALUES(?,?,?,?,?,?)",
                  (stamp, score_value, model, bureau, source, note))
    return stamp


def history(model=None, bureau=None):
    with db() as c:
        q, args = "SELECT * FROM reading WHERE 1=1", []
        if model:
            q += " AND model=?"
            args.append(model)
        if bureau:
            q += " AND bureau=?"
            args.append(bureau)
        return [dict(r) for r in c.execute(q + " ORDER BY at", args)]


def delta(model, bureau):
    rows = history(model, bureau)
    if len(rows) < 2:
        return None
    return rows[-1]["score"] - rows[-2]["score"]


def render():
    rows = history()
    if not rows:
        print("no readings recorded")
        return
    print("date        score  band          model            bureau      delta")
    for r in rows:
        d = delta(r["model"], r["bureau"])
        arrow = "—" if d is None else (f"+{d}" if d > 0 else str(d))
        print(f"{r['at']:<11} {r['score']:<6} {band(r['score']):<13} "
              f"{r['model']:<16} {r['bureau']:<11} {arrow}")
    models = {r["model"] for r in rows}
    if any(m.startswith("vantage") for m in models) and \
       any(m.startswith("fico") for m in models):
        print("\nnote: VantageScore and FICO are different scales on the same "
              "range — do not compare them directly.")


FREE = """
Where to get each one free, no card:
  annualcreditreport.com        all three bureaus, weekly, official
  experian.com                  FICO 8, Experian only
  Chase Credit Journey          VantageScore 3.0
  Discover Credit Scorecard     FICO 8, Experian
  Capital One CreditWise        VantageScore 3.0, TransUnion
  Amex / Citi / BofA apps       FICO 8 where offered, existing customers only

Only the bureau report itself is authoritative for disputes. Scores from
issuers lag and are not what an underwriter sees.
"""
