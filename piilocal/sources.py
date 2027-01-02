"""Shared source plumbing: UA, budget gate, JSON helper."""
from . import budget
from .http import Transport


class Denied(Exception):
    pass


def get(source, url, transport=None, headers=None, json_mode=True):
    """Fetch with budget gate and standard headers."""
    if not budget.spend(source):
        raise Denied(f"{source} daily cap")
    h = {"Accept": "application/json" if json_mode else "text/html"}
    h.update(headers or {})
    r = (transport or Transport()).with_retry("GET", url, headers=h, tries=2)
    if r.status == 429:
        raise Denied(f"{source} rate limited")
    return r
