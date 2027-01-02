"""Public licensing registries. NPI is live and keyless; FAA/FCC are bulk."""
import csv
from . import sources

NPI = "https://npiregistry.cms.hhs.gov/api/"


def npi(first, last, state=None, transport=None):
    """NPPES health provider lookup. Returns minimal rows."""
    q = f"?version=2.1&first_name={first}&last_name={last}&limit=20"
    if state:
        q += f"&state={state}"
    try:
        r = sources.get("npi", NPI + q, transport)
    except sources.Denied as e:
        return {"error": str(e)}
    if r.status != 200:
        return {"error": f"npi {r.status}"}
    rows = r.json().get("results") or []
    return {"count": len(rows), "providers": [
        {"npi": x.get("number"),
         "name": ((x.get("basic") or {}).get("first_name", "") + " "
                  + (x.get("basic") or {}).get("last_name", "")).strip(),
         "credential": (x.get("basic") or {}).get("credential"),
         "city": ((x.get("addresses") or [{}])[0]).get("city"),
         "state": ((x.get("addresses") or [{}])[0]).get("state")}
        for x in rows]}


def load_faa(path):
    """FAA aircraft registry MASTER.csv bulk import."""
    import sqlite3
    c = sqlite3.connect("registry.sqlite3")
    c.execute("CREATE TABLE IF NOT EXISTS reg(n_number TEXT, name TEXT, city TEXT, state TEXT, model TEXT)")
    n = 0
    with open(path, encoding="latin-1", newline="") as fh:
        for row in csv.DictReader(fh):
            c.execute("INSERT INTO reg VALUES(?,?,?,?,?)",
                      (row.get("N-NUMBER", "").strip(), row.get("NAME", "").strip(),
                       row.get("CITY", "").strip(), row.get("STATE", "").strip(),
                       row.get("MODEL", "").strip()))
            n += 1
    c.commit()
    c.close()
    return n
