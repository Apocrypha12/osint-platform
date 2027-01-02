"""Presence scoring against a broker search page.

Surname alone is not a hit — common names collide. Threshold on corroboration.
"""
import re
import urllib.parse

from .http import Transport

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")

LISTED = 5          # surname + one corroborator, or better
POSSIBLE = 3        # surname plus something weak

BLOCK_MARKERS = ("just a moment", "cf-browser-verification",
                 "enable javascript and cookies", "attention required",
                 "access denied", "captcha", "are you a robot")


def tokens(ident):
    name = (ident.get("full_name") or "").strip()
    parts = [p for p in re.split(r"\s+", name) if p]
    return {
        "first": (parts[0] if parts else "").lower(),
        "last": (parts[-1] if len(parts) > 1 else "").lower(),
        "city": (ident.get("city") or "").lower(),
        "state": (ident.get("state") or "").lower(),
        "zip": (ident.get("zip") or "")[:5],
        "phone4": (ident.get("phone") or "")[-4:],
        "street": " ".join((ident.get("addr1") or "").lower().split()[:2]),
    }


def build_url(template, ident):
    t = tokens(ident)
    url = template
    for k in ("first", "last", "city", "state", "zip"):
        url = url.replace("{" + k + "}", urllib.parse.quote(t[k]))
    url = url.replace("{name}", urllib.parse.quote(
        f"{t['first']} {t['last']}".strip()))
    return url


def flatten(body):
    return WS_RE.sub(" ", TAG_RE.sub(" ", body)).lower()


def score(body, ident):
    """Returns (score, matched tokens). Absence of the surname caps at 0."""
    t = tokens(ident)
    flat = flatten(body)
    if not t["last"] or t["last"] not in flat:
        return 0, []
    s, hit = 3, ["last"]
    if t["first"] and t["first"] in flat:
        s += 1
        hit.append("first")
    if t["zip"] and t["zip"] in flat:
        s += 3
        hit.append("zip")
    if t["city"] and t["city"] in flat:
        s += 2
        hit.append("city")
    if t["phone4"] and t["phone4"] in flat:
        s += 2
        hit.append("phone4")
    if t["street"] and t["street"] in flat:
        s += 2
        hit.append("street")
    return s, hit


def classify(score_value):
    if score_value >= LISTED:
        return "listed"
    if score_value >= POSSIBLE:
        return "possible"
    return "cleared"


def check(broker, ident, transport=None):
    """Returns (status, score, evidence)."""
    t = transport or Transport()
    if not broker.get("search_url"):
        return "unknown", 0, "no search url"
    url = build_url(broker["search_url"], ident)
    r = t.with_retry("GET", url, tries=2)
    if r.status in (403, 429) or r.status == 0:
        return "blocked", 0, f"http {r.status}"
    if r.status == 404:
        return "cleared", 0, "http 404"
    if r.status >= 400:
        return "error", 0, f"http {r.status}"
    low = flatten(r.body[:200000])
    if any(m in low for m in BLOCK_MARKERS) and len(low) < 3000:
        return "blocked", 0, "challenge page"
    s, hit = score(r.body, ident)
    return classify(s), s, ",".join(hit)
