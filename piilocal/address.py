"""USPS-style normalization plus the Census geocoder. Free, official, keyless."""
import json
import re
import urllib.parse

from .http import Transport

CENSUS = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"

SUFFIX = {"STREET": "ST", "AVENUE": "AVE", "AV": "AVE", "BOULEVARD": "BLVD",
          "ROAD": "RD", "DRIVE": "DR", "LANE": "LN", "COURT": "CT",
          "PLACE": "PL", "TERRACE": "TER", "CIRCLE": "CIR", "CIR": "CIR",
          "HIGHWAY": "HWY", "PARKWAY": "PKWY", "PKY": "PKWY", "TRAIL": "TRL",
          "SQUARE": "SQ", "ALLEY": "ALY", "CROSSING": "XING", "POINT": "PT",
          "RIDGE": "RDG", "SPRING": "SPG", "VIEW": "VW", "EXPRESSWAY": "EXPY",
          "FREEWAY": "FWY", "TURNPIKE": "TPKE"}
DIR = {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
       "NORTHEAST": "NE", "NORTHWEST": "NW", "SOUTHEAST": "SE",
       "SOUTHWEST": "SW"}
UNIT = {"APARTMENT": "APT", "APT": "APT", "SUITE": "STE", "STE": "STE",
        "BUILDING": "BLDG", "FLOOR": "FL", "ROOM": "RM", "RM": "RM"}
UNIT_RE = re.compile(r"\b(APT|APARTMENT|SUITE|STE|UNIT|BLDG|BUILDING|FL|FLOOR|RM|ROOM)\b\.?\s*#?\s*(\w+)", re.I)


def normalize(line):
    """Returns {line1, line2, city, state, zip5} or {} if unparseable."""
    s = re.sub(r"[#,]", " ", (line or "").upper())
    s = re.sub(r"\s+", " ", s).strip()
    unit = ""
    m = UNIT_RE.search(s)
    if m:
        unit = f"{UNIT.get(m.group(1).upper(), m.group(1).upper())} {m.group(2)}"
        s = s[:m.start()] + " " + s[m.end():]
    zm = re.search(r"\b(\d{5})(?:-\d{4})?\b", s)
    zip5 = zm.group(1) if zm else ""
    if zm:
        s = s[:zm.start()] + " " + s[zm.end():]
    sm = re.search(r"\b([A-Z]{2})\b\s*$", s.strip())
    state = sm.group(1) if sm else ""
    if sm:
        s = s[:sm.start()].strip()
    parts = [p for p in s.split(" ") if p]
    if not parts or not parts[0][:1].isdigit():
        return {}
    out = []
    for p in parts:
        out.append(DIR.get(p, SUFFIX.get(p, p)))
    city = ""
    if len(out) > 1 and not out[-1].isdigit():
        city = out.pop()
    if len(out) < 2:
        return {}
    return {"line1": " ".join(out), "line2": unit, "city": city,
            "state": state, "zip5": zip5}


def key(norm):
    """Dedupe key. Unit is deliberately excluded — same building, same place."""
    return "|".join([norm.get("line1", ""), norm.get("city", ""),
                     norm.get("state", ""), norm.get("zip5", "")])


def geocode(norm, transport=None, benchmark="Public_AR_Current"):
    """Census geocoder. Returns matched address, coords, county, tract."""
    if not norm.get("line1"):
        return {"error": "no address"}
    oneline = " ".join(x for x in (norm["line1"], norm.get("city"),
                                   norm.get("state"), norm.get("zip5")) if x)
    q = urllib.parse.urlencode({"address": oneline, "benchmark": benchmark,
                                "format": "json"})
    t = transport or Transport()
    r = t.with_retry("GET", f"{CENSUS}?{q}", tries=3)
    if r.status != 200:
        return {"error": f"census {r.status}"}
    try:
        matches = ((json.loads(r.body).get("result") or {}).get("addressMatches") or [])
    except Exception:
        return {"error": "parse error"}
    if not matches:
        return {"error": "no match", "query": oneline}
    m = matches[0]
    geo = m.get("geographies") or {}
    county = ((geo.get("Counties") or [{}])[0]).get("NAME")
    tract = ((geo.get("Census Tracts") or [{}])[0]).get("NAME")
    return {"matched": m.get("matchedAddress"),
            "lat": (m.get("coordinates") or {}).get("y"),
            "lon": (m.get("coordinates") or {}).get("x"),
            "county": county, "tract": tract,
            "exact": bool(m.get("tigerLine"))}
