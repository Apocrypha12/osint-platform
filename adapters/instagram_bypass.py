"""Bypass attempts for restricted Instagram profiles.

Tries multiple no-login endpoints in order. Some work better than others,
and Instagram rotates them over time. The attempts array is logged so you
can see which strategies are still alive.
"""
import json
import re
import requests

from adapters.library_lookups import try_php_scraper, try_private_api_web


UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
APP_ID = "936619743392459"


def _json(r):
    """Safely parse JSON response."""
    try:
        return r.json()
    except Exception:
        return None


def try_web_profile_info(username, session=None):
    """Try the web API endpoint with X-IG-App-ID header.

    This is the classic no-login endpoint and the most likely to work,
    but Instagram has been tightening it.
    """
    s = session or requests.Session()
    r = s.get(
        f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}",
        headers={"User-Agent": UA, "X-IG-App-ID": APP_ID,
                 "Accept": "*/*", "Referer": f"https://www.instagram.com/{username}/"},
        timeout=15,
    )
    j = _json(r)
    if r.status_code == 200 and j and j.get("data", {}).get("user"):
        return {"ok": True, "strategy": "web_profile_info", "user": j["data"]["user"]}
    return {"ok": False, "strategy": "web_profile_info", "http": r.status_code}


def try_mobile_api(username, session=None):
    """Try the mobile API endpoint.

    Same data as web endpoint, but uses a different host. Sometimes
    slips through when the web one doesn't.
    """
    s = session or requests.Session()
    r = s.get(
        f"https://i.instagram.com/api/v1/users/web_profile_info/?username={username}",
        headers={"User-Agent": "Instagram 219.0.0.12.117 Android", "X-IG-App-ID": APP_ID},
        timeout=15,
    )
    j = _json(r)
    if r.status_code == 200 and j and j.get("data", {}).get("user"):
        return {"ok": True, "strategy": "mobile_api", "user": j["data"]["user"]}
    return {"ok": False, "strategy": "mobile_api", "http": r.status_code}


def try_embed(username, session=None):
    """Try the embed page.

    Works for public posts, occasionally leaks profile JSON.
    Low hit rate on restricted accounts.
    """
    s = session or requests.Session()
    r = s.get(f"https://www.instagram.com/{username}/embed/",
              headers={"User-Agent": UA}, timeout=15)
    if r.status_code == 200 and "profile" in r.text.lower():
        m = re.search(
            r'window\.__additionalDataLoaded\s*\(\s*[\'"]profile[\'"]\s*,\s*(\{.*?\})\s*\)',
            r.text, re.S,
        )
        if m:
            try:
                return {"ok": True, "strategy": "embed", "user": json.loads(m.group(1))}
            except Exception:
                pass
    return {"ok": False, "strategy": "embed", "http": r.status_code, "error": "no profile data in page"}


def try_a1(username, session=None):
    """Try the deprecated ?__a=1 endpoint.

    This endpoint was deprecated years ago, but occasionally still
    returns a GraphQL blob. Cheap to try.
    """
    s = session or requests.Session()
    r = s.get(f"https://www.instagram.com/{username}/?__a=1&__d=dis",
              headers={"User-Agent": UA, "X-IG-App-ID": APP_ID}, timeout=15)
    j = _json(r)
    if r.status_code == 200 and j and j.get("graphql", {}).get("user"):
        return {"ok": True, "strategy": "a1", "user": j["graphql"]["user"]}
    return {"ok": False, "strategy": "a1", "http": r.status_code}


STRATEGY_MAP = {
    "web_profile_info": try_web_profile_info,
    "mobile_api": try_mobile_api,
    "embed": try_embed,
    "a1": try_a1,
    "private_api_web": try_private_api_web,
    "php_scraper": try_php_scraper,
}


def bypass(username: str, session=None, disabled=None) -> dict:
    """Try the no-login strategies in order, then the logged-in session if given.

    Strategies named in `disabled` are skipped. Returns ok, the winning strategy,
    the user data, and every attempt made.
    """
    disabled = disabled or set()
    attempts = []
    for name, fn in STRATEGY_MAP.items():
        if name in disabled:
            continue
        try:
            res = fn(username)
        except Exception as e:
            res = {"ok": False, "strategy": name, "error": str(e)}
        attempts.append(res)
        if res.get("ok") and res.get("user"):
            return {"ok": True, "strategy": name, "user": res["user"], "attempts": attempts}

    if session is not None and "authenticated" not in disabled:
        try:
            res = try_web_profile_info(username, session=session)
        except Exception as e:
            res = {"ok": False, "strategy": "authenticated", "error": str(e)}
        attempts.append(res)
        if res.get("ok") and res.get("user"):
            return {"ok": True, "strategy": "authenticated", "user": res["user"], "attempts": attempts}

    return {"ok": False, "attempts": attempts}
