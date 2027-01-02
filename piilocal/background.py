"""Composite run. Isolated sources, budget, legal gate, one bundle."""
import json
import os
import zipfile
from datetime import datetime, timezone

from . import (alias, address, emailtrace, phone, recalls,
               timeline, retention)
from .http import Transport

PERMITTED = {
    "self-research": ("no statutory basis needed", False),
    "employment": ("FCRA — verify independently", True),
    "tenancy": ("FCRA — verify independently", True),
    "credit": ("FCRA — verify independently", True),
    "insurance": ("FCRA — verify independently", True),
    "legal": ("litigation hold recommended", False),
    "fraud-investigation": ("document chain of custody", False),
}

BANNER = """\
Generated {at}
Purpose: {purpose} — {note}
{fcra}
Sources attempted: {n}  succeeded: {ok}  failed: {bad}
"""

FCRA = ("NOT a Consumer Reporting Agency. Not for FCRA-regulated decisions "
        "without independent verification.\n")


class Budget:
    """Hard cap on requests. Free tiers die silently - make ceiling explicit."""
    def __init__(self, cap=60):
        self.cap, self.used = cap, 0

    def spend(self):
        self.used += 1
        return self.used <= self.cap


def run(identity_data, purpose="self-research", sources=None, redact=False,
        out="bundle.zip", budget=60, transport=None):
    """Run composite background check. Per-source isolation, legal gate, one bundle."""
    if purpose not in PERMITTED:
        raise SystemExit(f"purpose must be one of {sorted(PERMITTED)}")

    note, fcra = PERMITTED[purpose]
    t = transport or Transport()
    b = Budget(budget)
    picked = sources or ["phone", "email", "alias"]

    sections, status = {}, {}

    # Phone
    if "phone" in picked and identity_data.get("phone"):
        if b.spend():
            try:
                sections["phone"] = phone.parse(identity_data["phone"])
                status["phone"] = "ok"
            except Exception as e:
                status["phone"] = f"error: {type(e).__name__}"
        else:
            status["phone"] = "skipped: budget"

    # Email
    if "email" in picked and identity_data.get("email"):
        if b.spend():
            try:
                sections["email"] = emailtrace.analyze(identity_data["email"], t)
                status["email"] = "ok"
            except Exception as e:
                status["email"] = f"error: {type(e).__name__}"
        else:
            status["email"] = "skipped: budget"

    # Alias
    if "alias" in picked and identity_data.get("full_name"):
        if b.spend():
            try:
                sections["alias"] = alias.variants(identity_data["full_name"])
                status["alias"] = "ok"
            except Exception as e:
                status["alias"] = f"error: {type(e).__name__}"
        else:
            status["alias"] = "skipped: budget"

    # Address
    if "address" in picked and identity_data.get("addr1"):
        if b.spend():
            try:
                addr = identity_data["addr1"]
                if identity_data.get("city"):
                    addr += f", {identity_data['city']}"
                if identity_data.get("state"):
                    addr += f", {identity_data['state']}"
                if identity_data.get("zip"):
                    addr += f" {identity_data['zip']}"
                norm = address.normalize(addr)
                geo = address.geocode(norm) if norm else {}
                sections["address"] = {"normalized": norm, "geocode": geo}
                status["address"] = "ok"
            except Exception as e:
                status["address"] = f"error: {type(e).__name__}"
        else:
            status["address"] = "skipped: budget"

    # Build timeline if DOB present
    identity_id = identity_data.get("id", 0)
    if identity_data.get("dob"):
        timeline.add(identity_id, identity_data["dob"], "birth",
                    "date of birth", "record")

    ok = sum(1 for v in status.values() if v == "ok")
    bad = sum(1 for v in status.values() if v.startswith("error"))
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("MANIFEST.txt", BANNER.format(
            at=stamp, purpose=purpose, note=note,
            fcra=FCRA if fcra else "", n=len(picked), ok=ok, bad=bad))
        z.writestr("status.json", json.dumps(status, indent=2))
        z.writestr("sections.json", json.dumps(sections, indent=2, default=str))
        z.writestr("timeline.md", timeline.render(identity_id))

        row = dict(identity_data)
        if redact and row.get("ssn"):
            row["ssn"] = "***-**-" + row["ssn"][-4:]
        z.writestr("identity.json", json.dumps(row, indent=2))

    return {"out": out, "status": status, "ok": ok, "bad": bad}
