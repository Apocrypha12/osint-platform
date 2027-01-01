"""Which sites an email address is registered on, through holehe's site modules."""
import hashlib

import httpx
import trio
from holehe.core import get_functions, import_submodules, is_email, launch_module

from scripts import evidence

TIMEOUT = 10
AVATAR = "https://www.gravatar.com/avatar/{digest}"


def gravatar(email: str) -> dict:
    digest = hashlib.md5(email.strip().lower().encode()).hexdigest()
    try:
        response = httpx.get(AVATAR.format(digest=digest), params={"d": "404"}, timeout=TIMEOUT)
    except httpx.HTTPError:
        return {"exists": None, "avatar_url": None}
    if response.status_code == 200:
        return {"exists": True, "avatar_url": AVATAR.format(digest=digest)}
    if response.status_code == 404:
        return {"exists": False, "avatar_url": None}
    return {"exists": None, "avatar_url": None}


async def _check(email, websites, out):
    client = httpx.AsyncClient(timeout=TIMEOUT)
    try:
        async with trio.open_nursery() as nursery:
            for website in websites:
                nursery.start_soon(launch_module, website, email, client, out)
    finally:
        await client.aclose()


def find_accounts(email: str, db=None) -> dict:
    if not is_email(email):
        raise ValueError("Enter a full email address, such as name@example.com")
    websites = get_functions(import_submodules("holehe.modules"))
    out = []
    trio.run(_check, email, websites, out)
    found = sorted(
        (
            {
                "site": r["name"],
                "domain": r["domain"],
                "recovery_email": r.get("emailrecovery"),
                "recovery_phone": r.get("phoneNumber"),
            }
            for r in out if r.get("exists")
        ),
        key=lambda r: r["site"],
    )
    answered = len({r["name"] for r in out if not r.get("rateLimit")})
    picture = gravatar(email)
    result = {
        "found": found,
        "answered": answered,
        "total": len(websites),
        "rate_limited": sorted({r["name"] for r in out if r.get("rateLimit")}),
        "gravatar": picture,
    }
    if db is not None:
        seed = f"email:{email.strip().lower()}"
        changes = [evidence.record(db, seed, "holehe", [
            {"a": seed, "relation": "registered on", "b": f"site:{f['site']}", "status": "observed",
             "source": f["domain"]} for f in found], ok=answered > 0)]
        changes.append(evidence.record(db, seed, "gravatar", [
            {"a": seed, "relation": "has a gravatar picture", "b": "site:gravatar.com", "status": "observed",
             "source": picture["avatar_url"]}] if picture["exists"] else [], ok=picture["exists"] is not None))
        result["changes"] = changes
        result["graph"] = evidence.graph(db, seed)
    return result
