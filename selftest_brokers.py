#!/usr/bin/env python3
"""Offline. Fake transport. Must end 0 failed."""
import os, tempfile, csv, sys
from pathlib import Path
os.environ["PII_DB"] = str(Path(tempfile.mkdtemp()) / "b.db")

from piilocal.http import Fake, Response
from piilocal import brokers, detect, recheck

P = F = 0
def ok(n, c):
    global P, F
    if c: P += 1
    else:
        F += 1; print("FAIL", n)

IDENT = {"full_name": "Dana R Whitfield", "city": "Chicago", "state": "IL",
         "zip": "60625", "addr1": "4412 N Oakley Ave", "phone": "7735550117"}

ok("tok_last", detect.tokens(IDENT)["last"] == "whitfield")
ok("tok_zip", detect.tokens(IDENT)["zip"] == "60625")
ok("tok_street", detect.tokens(IDENT)["street"] == "4412 n")
ok("url_sub", "dana%20whitfield" in detect.build_url(
    "https://x/s?n={name}", IDENT))
ok("flatten_strips", " hi there" in detect.flatten("<b>Hi</b>  there"))

ok("score_name_only", detect.score("Whitfield", IDENT)[0] == 3)
ok("score_full", detect.score("Dana Whitfield, Chicago IL 60625", IDENT)[0] >= 8)
ok("classify_listed", detect.classify(6) == "listed")
ok("classify_possible", detect.classify(3) == "possible")
ok("classify_cleared", detect.classify(1) == "cleared")
ok("no_surname_zero", detect.score("Dana Smith, Chicago IL 60625", IDENT)[0] == 0)

B = {"id": 1, "name": "Example", "search_url": "https://x/s?n={name}"}
ok("check_hit", detect.check(B, IDENT, Fake([("GET", "https://x/s",
    Response(200, "Dana Whitfield Chicago IL 60625"))]))[0] == "listed")
ok("check_miss", detect.check(B, IDENT, Fake([("GET", "https://x/s",
    Response(200, "nothing here"))]))[0] == "cleared")
ok("check_403", detect.check(B, IDENT, Fake([("GET", "https://x/s",
    Response(403, ""))]))[0] == "blocked")
ok("check_challenge", detect.check(B, IDENT, Fake([("GET", "https://x/s",
    Response(200, "Just a moment..."))]))[0] == "blocked")
ok("check_404", detect.check(B, IDENT, Fake([("GET", "https://x/s",
    Response(404, ""))]))[0] == "cleared")

csvp = Path(os.environ["PII_DB"]).parent / "c.csv"
csvp.write_text("name,domain,search_url,optOutUrl,search_fillable\n"
                "Alpha,alpha.test,https://a/s?n={name},https://a/opt,true\n"
                "Beta,beta.test,,https://b/opt,false\n")
brokers.init()
added, skipped = brokers.import_catalog(str(csvp))
ok("import_all", added == 2)
added2, _ = brokers.import_catalog(str(csvp), only_fillable=True)
ok("import_fillable_dedupes", added2 == 0)
ok("searchable_only_one", len(brokers.all_brokers(searchable_only=True)) == 1)

brokers.mark(1, 7, "listed", 8, "last,zip")
ok("mark_stored", brokers.listings(7)[0]["status"] == "listed")
brokers.mark(1, 7, "listed", 8, "last,zip")
ok("mark_idempotent", len(brokers.listings(7)) == 1)

# Test diff_new with a fresh identity that has no prior listing
new, back, gone = recheck.diff(99, [(1, "listed", 8, "x")])
ok("diff_new", new and not back)
brokers.mark(1, 7, "cleared")
new, back, gone = recheck.diff(7, [(1, "listed", 8, "x")])
ok("diff_reappear", back and not new)
brokers.mark(1, 7, "listed")
new, back, gone = recheck.diff(7, [(1, "cleared", 0, "")])
ok("diff_cleared", gone == [1])
new, back, gone = recheck.diff(7, [(1, "blocked", 0, "")])
ok("diff_blocked_not_gone", gone == [])

ok("summary_counts", brokers.summary(7).get("listed") == 1)
ok("statuses_known", set(brokers.summary(7)) <= set(brokers.STATUSES))

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
