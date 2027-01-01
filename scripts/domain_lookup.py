"""Registration, DNS and certificate history for a domain, from public no-key services."""
import re

import httpx

DOMAIN = re.compile(r"(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
TIMEOUT = 20
RECORD_TYPES = ("A", "AAAA", "MX", "NS", "TXT")
SUBDOMAIN_LIMIT = 200


def lookup(domain: str) -> dict:
    name = domain.strip().lower()
    if not DOMAIN.fullmatch(name):
        raise ValueError("Enter a domain name, such as example.com")
    errors = {}
    registration = _rdap(name, errors)
    dns = _dns(name, errors)
    subdomains = _subdomains(name, errors)
    return {"domain": name, "registration": registration, "dns": dns,
            "subdomains": subdomains, "errors": errors}


def _rdap(name, errors):
    try:
        response = httpx.get(f"https://rdap.org/domain/{name}", timeout=TIMEOUT, follow_redirects=True)
    except httpx.HTTPError as error:
        errors["registration"] = str(error)
        return None
    if response.status_code == 404:
        return {"registered": False}
    if response.status_code != 200:
        errors["registration"] = f"HTTP {response.status_code}"
        return None
    data = response.json()
    return {
        "registered": True,
        "registrar": _registrar(data),
        "status": data.get("status", []),
        "events": {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])},
        "nameservers": [ns.get("ldhName") for ns in data.get("nameservers", []) if ns.get("ldhName")],
    }


def _registrar(data):
    for entity in data.get("entities", []):
        if "registrar" in entity.get("roles", []):
            for field in entity.get("vcardArray", [None, []])[1]:
                if field[0] == "fn":
                    return field[3]
    return None


def _dns(name, errors):
    records = {}
    for kind in RECORD_TYPES:
        try:
            response = httpx.get("https://dns.google/resolve", params={"name": name, "type": kind}, timeout=TIMEOUT)
            response.raise_for_status()
        except httpx.HTTPError as error:
            errors[f"dns {kind}"] = str(error)
            continue
        answers = response.json().get("Answer", [])
        if answers:
            records[kind] = [a["data"] for a in answers]
    return records


def _subdomains(name, errors):
    try:
        response = httpx.get("https://crt.sh/", params={"q": f"%.{name}", "output": "json"}, timeout=TIMEOUT)
        response.raise_for_status()
        rows = response.json()
    except (httpx.HTTPError, ValueError) as error:
        errors["certificates"] = str(error)
        return []
    names = set()
    for row in rows:
        for entry in row.get("name_value", "").split("\n"):
            entry = entry.strip().lower()
            if entry.endswith(name) and not entry.startswith("*"):
                names.add(entry)
    return sorted(names)[:SUBDOMAIN_LIMIT]
