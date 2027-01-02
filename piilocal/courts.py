"""CourtListener search. Free account, free token, official API."""
import os

from .http import Transport

API = "https://www.courtlistener.com/api/rest/v4/search/"


def search(query, kind="r", transport=None):
    """kind: r = RECAP dockets, o = opinions."""
    token = os.environ.get("COURTLISTENER_TOKEN", "")
    if not token:
        raise SystemExit("COURTLISTENER_TOKEN not set")
    t = transport or Transport()
    r = t.with_retry("GET", f"{API}?q={query}&type={kind}",
                     headers={"Authorization": f"Token {token}"}, tries=2)
    if r.status != 200:
        return {"error": f"courtlistener {r.status}"}
    rows = r.json().get("results") or []
    return {"count": r.json().get("count"), "results": [
        {"case": x.get("caseName"), "court": x.get("court"),
         "date": x.get("dateFiled"), "docket": x.get("docketNumber"),
         "url": x.get("absolute_url")} for x in rows[:25]]}
