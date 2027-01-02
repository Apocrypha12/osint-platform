"""NHTSA recalls. Free, official, keyless."""
from .http import Transport

API = "https://api.nhtsa.dot.gov/recalls/recallsByVehicle"


def by_vehicle(make, model, year, transport=None):
    t = transport or Transport()
    q = f"make={make}&model={model}&modelYear={year}"
    r = t.with_retry("GET", f"{API}?{q}", tries=2)
    if r.status != 200:
        return {"error": f"nhtsa {r.status}"}
    rows = r.json().get("results") or []
    return {"count": len(rows), "recalls": [
        {"campaign": x.get("NHTSACampaignNumber"),
         "component": x.get("Component"),
         "summary": x.get("Summary"),
         "remedy": x.get("Remedy"),
         "date": x.get("ReportReceivedDate")} for x in rows]}
