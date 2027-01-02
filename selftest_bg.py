#!/usr/bin/env python3
"""Test background check, timeline, retention, search. Offline."""
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

os.environ["PII_DB"] = str(Path(tempfile.mkdtemp()) / "g.db")

from piilocal import background, identity, timeline, retention
from piilocal.http import Fake, Response

P = F = 0


def ok(n, c):
    global P, F
    if c:
        P += 1
    else:
        F += 1
        print("FAIL", n)


# Initialize databases
identity.init()
timeline.init()

# Create test identity
iid = identity.upsert({
    "full_name": "Dana R Whitfield",
    "dob": "1987-04-12",
    "ssn": "530-17-1870",
    "phone": "7735550117",
    "email": "d@x.com",
    "addr1": "4412 N Oakley Ave",
    "city": "Chicago",
    "state": "IL",
    "zip": "60625"
}, "manual")

# Test search
ok("search_name", len(identity.search("Whitfield")) == 1)
ok("search_partial", len(identity.search("Oakley")) == 1)
ok("search_miss", identity.search("zzz") == [])

# Test timeline
ok("timeline_empty", "no dated events" in timeline.render(iid))
timeline.add(iid, "2026-11-02", "breach", "RedLine log", "cavalier")
ok("timeline_renders", "RedLine" in timeline.render(iid))
timeline.add(iid, "2026-11-02", "breach", "RedLine log", "cavalier")
ok("timeline_dedupes", timeline.render(iid).count("RedLine") == 1)

# Test retention
ok("purge_dry", retention.purge(0, dry_run=True).get("event", 0) >= 1)
ok("purge_keeps_rows", "RedLine" in timeline.render(iid))
retention.purge(0)
ok("purge_deletes", "_no dated events_" in timeline.render(iid))

# Test background check - isolated sources
out1 = str(Path(os.environ["PII_DB"]).parent / "o1.zip")
r = background.run(
    {"full_name": "Dana R Whitfield", "phone": "7735550117", "email": "d@x.com"},
    out=out1,
    sources=["phone", "alias", "email"],
    transport=Fake([("GET", "cloudflare", Response(200, '{"Answer":[]}')),])
)
ok("run_ok", r["ok"] >= 2)
with zipfile.ZipFile(out1) as z:
    ok("has_manifest", "MANIFEST.txt" in z.namelist())
    ok("has_status", "status.json" in z.namelist())
    ok("has_sections", "sections.json" in z.namelist())
    man = z.read("MANIFEST.txt").decode()
    ok("manifest_purpose", "self-research" in man)

# Test FCRA flagging
out2 = str(Path(os.environ["PII_DB"]).parent / "o2.zip")
r2 = background.run(
    {"full_name": "Test", "phone": "8005550000"},
    purpose="employment",
    out=out2,
    sources=["phone"]
)
with zipfile.ZipFile(out2) as z:
    ok("employment_flags_fcra", "FCRA" in z.read("MANIFEST.txt").decode())

# Test budget blocking
out3 = str(Path(os.environ["PII_DB"]).parent / "o3.zip")
r3 = background.run(
    {"full_name": "Test", "phone": "8005550000"},
    out=out3,
    sources=["phone", "email", "alias"],
    budget=0
)
ok("budget_blocks", r3["status"].get("phone") == "skipped: budget")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
