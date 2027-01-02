"""Helpers for reading the profile info platforms show to signed-out visitors."""
import html
import re
from urllib.parse import quote

import requests

MULTIPLIERS = {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}


class ProfileUnavailable(RuntimeError):
    """The account does not exist, is private, or is hidden from signed-out visitors."""


def fetch(url_template: str, username: str, headers: dict = None) -> requests.Response:
    response = requests.get(
        url_template.format(quote(username, safe="")),
        headers={"User-Agent": "OSINT/1.0", "Accept-Language": "en-US,en", **(headers or {})},
        timeout=30,
    )
    if response.status_code == 404:
        raise ProfileUnavailable(f"No public profile found for {username}")
    response.raise_for_status()
    response.encoding = "utf-8"
    return response


def meta(page: str, name: str) -> str | None:
    """Content of the first <meta> tag whose property or name matches."""
    match = re.search(
        rf'<meta (?:property|name)="{re.escape(name)}" content="([^"]*)"', page
    )
    return html.unescape(match[1]) if match else None


def count_before(text: str, label: str) -> int | None:
    """Parse '28,747,616 followers' or '37.9M Followers' (the latter is rounded by the site)."""
    match = re.search(rf"([\d.,]+)\s*([KMB]?)\s+{label}", text, re.IGNORECASE)
    if not match:
        return None
    number, suffix = match[1].replace(",", ""), match[2].upper()
    return round(float(number) * MULTIPLIERS[suffix])
