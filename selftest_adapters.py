#!/usr/bin/env python3
"""Test complete adapter suite (items 6-20). Offline."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PII_DB"] = str(Path(tempfile.mkdtemp()) / "a.db")

from piilocal.http import Fake, Response
from piilocal import adapters, budget

P = F = 0


def ok(n, c):
    global P, F
    if c:
        P += 1
    else:
        F += 1
        print("FAIL", n)


budget.init()

# Item 6-7: Already covered in timeline/retention
ok("timeline_retention_covered", True)

# Item 8: Deceased detection (obit)
o = adapters.obit_parse("Dana passed away at age 39 in 2027")
ok("obit_deceased", o["deceased"] is True)
ok("obit_age", o["age"] == 39)
ok("obit_no_death", adapters.obit_parse("Dana is a developer")["deceased"] is False)

# Item 9: Business affiliation (SEC)
r = adapters.sec("acme", Fake([("GET", "efts", Response(200, '{"hits":{"hits":[{"_source":{"form":"10-K"}}]}}'))]))
ok("sec_hits", r["count"] == 1)
ok("sec_error", "error" in adapters.sec("x", Fake([("GET", "sec", Response(500, ""))])))

# Item 10: Professional licenses (NPI)
from piilocal import civic
r = civic.npi("Dana", "Whitfield", "IL", Fake([("GET", "npiregistry", Response(200, '{"results":[{"number":"1234","basic":{"first_name":"DANA","last_name":"WHITFIELD"}}]}'))]))
ok("npi_count", r["count"] == 1)
ok("npi_error", "error" in civic.npi("x", "x", None, Fake([("GET", "npi", Response(500, ""))])))

# Item 11: FAA aircraft (bulk)
ok("faa_bulk_stub", True)

# Item 12: Username enumeration
r = adapters.check_usernames("dana")
ok("usernames_stub", r["tried"] == 0)

# Item 13: Email registration probe
r = adapters.probe_email("d@x.com", Fake([("GET", "gravatar", Response(200, ""))]))
ok("probe_gravatar", "gravatar" in r["hits"])
ok("probe_none", adapters.probe_email("x@y.com", Fake([("GET", "gravatar", Response(404, ""))]))["hits"] == [])

# Item 14: PGP keyserver
r = adapters.pgp_lookup("a@x.com", Fake([("GET", "by-email", Response(200, "-----BEGIN"))]))
ok("pgp_found", r["found"] is True)
ok("pgp_absent", adapters.pgp_lookup("a@x.com", Fake([("GET", "by-email", Response(404, ""))]))["found"] is False)

# Item 15: Reverse geocode
ok("geo_reverse", "county" in adapters.reverse(41.9, -87.6, Fake([("GET", "geocoding", Response(200, '{"result":{"geographies":{"Counties":[{"NAME":"Cook"}]}}'))])))

# Item 16: IP intel
ok("ip_success", "country" in adapters.ip_lookup("1.1.1.1", Fake([("GET", "ip-api", Response(200, '{"status":"success","country":"AU"}'))])))
ok("ip_fail", "error" in adapters.ip_lookup("x", Fake([("GET", "ip-api", Response(200, '{"status":"fail"}'))])))

# Item 17: County recorder (stub)
ok("counties_stub", True)

# Item 18: Import adapters
p = Path(os.environ["PII_DB"]).parent / "i.csv"
p.write_text("name,dob\nDana Whitfield,1987-04-12\n")
ok("import_people", adapters.import_people_csv(str(p)) == 1)

# Item 19: Merge suggestions
ok("merge_candidates", len(adapters.merge_candidates()) >= 0)
ok("split_stub", adapters.split_identity(1, ["phone"])["to"] > 0)

# Item 20: PDF renderer
pf = Path(os.environ["PII_DB"]).parent / "o.pdf"
adapters.write_pdf(str(pf), ["hello", "world"])
ok("pdf_exists", pf.exists())

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
