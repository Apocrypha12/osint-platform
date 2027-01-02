#!/usr/bin/env python3
"""Test all new intelligence modules. Offline. Fake transport."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PII_DB"] = str(Path(tempfile.mkdtemp()) / "x.db")

from piilocal.http import Fake, Response
from piilocal import phone, dea, vin, address, credit, emailtrace, alias

P = F = 0

def ok(n, c):
    global P, F
    if c:
        P += 1
    else:
        F += 1
        print("FAIL", n)

# Phone tests
result = phone.parse("773-555-0117")
ok("phone_valid", result["valid"])
ok("phone_region", result["region"] == "IL")
ok("phone_npa", result["npa"] == "773")
ok("phone_formatted", "(" in result["formatted"])

ok("phone_tollfree", phone.parse("800-555-0100")["class"] == "toll-free")
ok("phone_bad_npa", not phone.parse("073-555-0117")["valid"])

# DEA tests
dea_result = dea.check("BB1234563")
ok("dea_valid", dea_result["valid"])
ok("dea_type", dea_result["type"])

ok("dea_bad_format", not dea.check("BAD")["valid"])
dea_bad = dea.check("AA1234561")
ok("dea_checksum_fail", not dea_bad["valid"])

# VIN tests
ok("vin_valid", vin.valid("1HGCM82633A004352"))
ok("vin_invalid_len", not vin.valid("1HGCM82633A00435"))
ok("vin_invalid_char", not vin.valid("1HGCM8263IA004352"))
ok("vin_check_digit", vin.check_digit("1HGCM82633A004352") == "3")
ok("vin_check_x", vin.check_digit("1M8GDM9A0KP042788") == "X")
ok("vin_wmi_us", vin.wmi("1HGCM82633A004352")["region"] == "US")
ok("vin_wmi_de", vin.wmi("WBA3A5C51DF123456")["region"] == "DE")

# Address tests
addr = address.normalize("4412 n oakley avenue, apt 3, chicago, il 60625")
ok("addr_line1", addr["line1"] == "4412 N OAKLEY AVE")
ok("addr_line2", addr["line2"] == "APT 3")
ok("addr_city", addr["city"] == "CHICAGO")
ok("addr_state", addr["state"] == "IL")
ok("addr_zip", addr["zip5"] == "60625")

ok("addr_key_excludes_unit", "APT" not in address.key(addr))
ok("addr_no_number_fails", address.normalize("oakley ave chicago il") == {})
ok("addr_dir_abbrev", address.normalize("100 south main street chicago il 60601")
   ["line1"] == "100 S MAIN ST")

# Credit tests
credit.init()
credit.record(712, "fico8", "equifax", at="2026-01-01")
credit.record(728, "fico8", "equifax", at="2026-04-01")

ok("credit_band_high", credit.band(810) == "exceptional")
ok("credit_band_low", credit.band(520) == "poor")
ok("credit_band_boundary", credit.band(670) == "good")
ok("credit_delta_positive", credit.delta("fico8", "equifax") == 16)
ok("credit_history_count", len(credit.history()) == 2)
ok("credit_delta_needs_two", credit.delta("fico8", "experian") is None)

credit.record(700, "vantage3", "transunion")
ok("credit_mixed_models", len(credit.history(model="vantage3")) == 1)

try:
    credit.record(900, "fico8", "equifax")
    ok("credit_range_guard", False)
except ValueError:
    ok("credit_range_guard", True)

# Email tests
email = "test+tag@example.com"
result = emailtrace.analyze(email, Fake([
    ("GET", "cloudflare-dns.com", Response(200, '{"Answer":[{"data":"10 mail.example.com"}]}')),
]))
ok("email_valid", result["valid"])
ok("email_plus_tag", result["plus_tag"] == "tag")
ok("email_not_role", not result["role"])

role_email = emailtrace.analyze("admin@example.com", Fake([]))
ok("email_role_detected", role_email["role"])

ok("email_disposable", emailtrace.analyze("test@mailinator.com", Fake([]))["disposable"])
ok("email_gravatar", len(result["gravatar"]) == 32)

bad_email = emailtrace.analyze("notanemail", Fake([]))
ok("email_bad_syntax", not bad_email["valid"])

# Alias tests
result = alias.variants("James Robert Smith")
ok("alias_has_jim", "jim smith" in [x.lower() for x in result])
ok("alias_has_initial", "j smith" in [x.lower() for x in result])
ok("alias_no_middle_basic", len(alias.variants("James Smith")) > 0)
ok("alias_empty_returns_empty", alias.variants("") == [])

# Bundle tests (simplified)
import tempfile
import zipfile

with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
    from piilocal import bundle
    bundle.build(f.name, {"test": "data"}, purpose="self-research")
    with zipfile.ZipFile(f.name, "r") as z:
        files = z.namelist()
        ok("bundle_manifest_created", "MANIFEST.txt" in files)
        ok("bundle_data_created", "data.json" in files)
        manifest = z.read("MANIFEST.txt").decode()
        ok("bundle_manifest_has_purpose", "self-research" in manifest)

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
