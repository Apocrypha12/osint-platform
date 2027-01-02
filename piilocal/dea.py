"""DEA registration number checksum. Offline."""
import re

TYPES = {"A": "deprecated/mid-level", "B": "hospital/clinic",
         "C": "practitioner", "D": "teaching institution",
         "E": "pharmacy", "F": "practitioner", "G": "practitioner",
         "H": "practitioner", "J": "manufacturer", "K": "distributor",
         "L": "importer", "M": "practitioner", "P": "practitioner",
         "R": "researcher", "S": "practitioner", "U": "practitioner",
         "X": "practitioner (buprenorphine)"}

DEA_RE = re.compile(r"^([A-Z])([A-Z9])(\d{7})$")


def check(number):
    """Validate format and checksum.

    Note: a valid checksum proves the number is well-formed, not that it is
    active. The DEA does not publish a queryable registry.
    """
    n = re.sub(r"[\s-]", "", (number or "")).upper()
    m = DEA_RE.match(n)
    if not m:
        return {"valid": False, "reason": "expected 2 letters + 7 digits"}
    t, _, digits = m.groups()
    if t not in TYPES:
        return {"valid": False, "reason": f"unknown registrant type {t}"}
    d = [int(c) for c in digits]
    total = d[0] + d[2] + d[4] + 2 * (d[1] + d[3] + d[5])
    ok = total % 10 == d[6]
    return {"valid": ok, "type": TYPES[t],
            "expected_check": total % 10, "given_check": d[6]}
