"""VIN validation and decode. NHTSA vPIC is free, official, and keyless."""
import json
import re

from .http import Transport

VPIC = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues"
TRANS = {**{c: str(i % 9 + 1) for i, c in enumerate("ABCDEFGH")},
         "J": "1", "K": "2", "L": "3", "M": "4", "N": "5", "P": "7",
         "R": "9", **{c: str(i % 9 + 2) for i, c in enumerate("STUVWXYZ")}}
TRANS["S"] = "2"; TRANS["T"] = "3"; TRANS["U"] = "4"
TRANS["V"] = "5"; TRANS["W"] = "6"; TRANS["X"] = "7"
TRANS["Y"] = "8"; TRANS["Z"] = "9"
WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]
VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")


def check_digit(vin):
    v = vin.upper()
    total = 0
    for c, w in zip(v, WEIGHTS):
        if c.isdigit():
            total += int(c) * w
        elif c in TRANS:
            total += int(TRANS[c]) * w
    r = total % 11
    return "X" if r == 10 else str(r)


def valid(vin):
    """17 chars, no I/O/Q, and position 9 must carry the correct check digit.

    North American VINs only — EU/JP chassis numbers skip the check digit and
    will fail here.
    """
    v = re.sub(r"[\s-]", "", (vin or "")).upper()
    if not VIN_RE.match(v):
        return False
    return v[8] == check_digit(v)


def wmi(vin):
    """First 3 = World Manufacturer Identifier. First char is region."""
    region = {"1": "US", "4": "US", "5": "US", "2": "CA", "3": "MX",
              "J": "JP", "K": "KR", "L": "CN", "S": "UK", "V": "FR",
              "W": "DE", "Y": "SE", "Z": "IT", "9": "BR"}
    v = vin.upper()
    return {"wmi": v[:3], "region": region.get(v[0], "?")}


def decode(vin, transport=None):
    """Full decode via vPIC. Returns a trimmed dict; raw rows kept for audit."""
    v = re.sub(r"[\s-]", "", vin).upper()
    if not valid(v):
        return {"vin": v, "valid": False, "error": "check digit"}
    t = transport or Transport()
    url = f"{VPIC}?VIN={v}&format=json"
    r = t.with_retry("GET", url, tries=3)
    if r.status != 200:
        return {"vin": v, "valid": True, "error": f"vpic {r.status}"}
    try:
        data = json.loads(r.body)
        rows = (data.get("Results") or [{}])[0]
    except Exception:
        return {"vin": v, "valid": True, "error": "parse error"}
    keep = ("Make", "Model", "ModelYear", "BodyClass", "VehicleType",
            "DriveType", "FuelTypePrimary", "EngineCylinders",
            "DisplacementL", "PlantCountry", "Series", "Trim")
    out = {"vin": v, "valid": True, **wmi(v)}
    for k in keep:
        if rows.get(k):
            out[k.lower()] = rows[k]
    if rows.get("ErrorText"):
        out["notes"] = rows["ErrorText"]
    return out


PLATE_RE = re.compile(r"^[A-Z0-9]{1,8}$")


def plate_ok(plate):
    return bool(PLATE_RE.match(re.sub(r"[\s-]", "", (plate or "")).upper()))
