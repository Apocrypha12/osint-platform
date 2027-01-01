"""Which sites an email address is registered on, through holehe's site modules."""
import hashlib

import httpx
import trio
from holehe.core import get_functions, import_submodules, is_email, launch_module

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


def find_accounts(email: str) -> dict:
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
    return {
        "found": found,
        "answered": len({r["name"] for r in out if not r.get("rateLimit")}),
        "total": len(websites),
        "rate_limited": sorted({r["name"] for r in out if r.get("rateLimit")}),
        "gravatar": gravatar(email),
    }
