"""Email surface: syntax, MX, SPF/DMARC, gravatar, role, disposable.

DNS goes over DoH so there is no resolver dependency.
"""
import hashlib
import re

from .http import Transport

DOH = "https://cloudflare-dns.com/dns-query"
SYNTAX = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
ROLE = {"admin", "administrator", "info", "support", "sales", "billing",
        "noreply", "no-reply", "postmaster", "webmaster", "abuse", "hello",
        "contact", "office", "team", "jobs", "hr", "press", "legal"}
DISPOSABLE = {"mailinator.com", "guerrillamail.com", "10minutemail.com",
              "temp-mail.org", "yopmail.com", "sharklasers.com",
              "trashmail.com", "getnada.com", "dispostable.com",
              "maildrop.cc", "mytemp.email", "throwawaymail.com"}


def _doh(name, rtype, transport):
    r = transport.with_retry(
        "GET", f"{DOH}?name={name}&type={rtype}",
        headers={"Accept": "application/dns-json"}, tries=2)
    if r.status != 200:
        return []
    return [a.get("data", "") for a in (r.json().get("Answer") or [])]


def analyze(address, transport=None):
    """Structured surface. Nothing here proves the mailbox exists."""
    a = (address or "").strip().lower()
    if not SYNTAX.match(a):
        return {"valid": False, "reason": "syntax"}
    local, _, domain = a.partition("@")
    t = transport or Transport()
    base = local.split("+")[0]
    out = {
        "valid": True,
        "address": a,
        "local": local, "domain": domain,
        "plus_tag": local.split("+")[1] if "+" in local else None,
        "role": base in ROLE,
        "disposable": domain in DISPOSABLE,
        "gravatar": hashlib.md5(a.encode()).hexdigest(),
        "mx": sorted(_doh(domain, "MX", t))[:5],
        "spf": [r for r in _doh(domain, "TXT", t) if "v=spf1" in r.lower()],
        "dmarc": [r for r in _doh(f"_dmarc.{domain}", "TXT", t)
                  if "v=dmarc1" in r.lower()],
    }
    out["accepts_mail"] = bool(out["mx"])
    out["weak_dmarc"] = (not out["dmarc"]) or any(
        "p=none" in d.lower() for d in out["dmarc"])
    return out
