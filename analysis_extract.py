"""Bio contact extraction — emails, phones, links from profile bios."""
from __future__ import annotations

import re

# Regex patterns for contact info
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")
URL_RE = re.compile(r"https?://[^\s]+|www\.[^\s]+")


def extract_contacts(text: str) -> dict:
    """Extract emails, phones, links from text (typically bio).

    Returns: {
        "emails": [...],
        "phones": [...],
        "links": [...],
    }
    """
    t = text or ""

    emails = sorted(set(EMAIL_RE.findall(t)))
    phones = sorted(set(PHONE_RE.findall(t)))
    links = sorted(set(URL_RE.findall(t)))

    return {
        "emails": emails,
        "phones": phones,
        "links": links,
    }


def extract_from_profiles(db_path) -> dict[int, dict]:
    """Extract contacts from all target bios in database.

    Returns: {target_id: {"emails": [...], "phones": [...], "links": [...]}, ...}
    """
    from db import connect

    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT id, bio FROM targets WHERE bio IS NOT NULL").fetchall()
    finally:
        conn.close()

    results = {}
    for row in rows:
        contacts = extract_contacts(row["bio"])
        if any(contacts.values()):  # Only include if found something
            results[row["id"]] = contacts

    return results
