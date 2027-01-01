"""Yandex CBIR reverse image search via ScrapingBee API.

Structured results: sites, domains, similar, OCR, tags.
75 credits per lookup — cache mandatory.
"""
from __future__ import annotations

import json

from yandex_reverse_image_api import YandexReverseImage

from db import connect, utcnow_iso


def reverse_image_search(api_key: str, image_url: str) -> dict:
    """Query Yandex CBIR for image matches (75 ScrapingBee credits).

    Returns: {
        "sites": [{domain, title, url}, ...],
        "domains": [{domain, count}, ...],
        "similar": [{url, size}, ...],
        "tags": [tag, ...],
        "ocr": extracted text,
    }

    Returns error if image not usable by Yandex.
    """
    bee = YandexReverseImage(api_key)

    # Check if Yandex can fetch the image
    check = bee.check_image(image_url)
    if not check.get("usable"):
        return {
            "error": "Image not usable by Yandex (expired CDN URL, 404, etc.)",
            "check": check,
        }

    return {
        "sites": bee.sites(image_url),          # Pages carrying image
        "domains": bee.domains(image_url),      # Summary by domain
        "similar": bee.similar(image_url),      # Visually similar images
        "tags": bee.tags(image_url),            # Image tags/labels
        "ocr": bee.ocr(image_url),              # Text in image
        "fetched_at": utcnow_iso(),
    }


def cached_reverse_search(
    db_path: str, target_id: int, image_url: str, api_key: str
) -> dict:
    """Query Yandex CBIR with caching.

    First call: hits API (75 credits)
    Subsequent calls: cache hit (free)

    Cache key: (target_id, image_url) — same image on same target reuses result.
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT result_json FROM reverse_image_results "
            "WHERE target_id=? AND image_url=?",
            (target_id, image_url),
        ).fetchone()
        if row:
            return json.loads(row["result_json"])
    finally:
        conn.close()

    # Cache miss — query API
    result = reverse_image_search(api_key, image_url)

    # Store result (to avoid re-querying)
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO reverse_image_results "
            "(target_id, image_url, result_json, fetched_at) VALUES (?, ?, ?, ?)",
            (target_id, image_url, json.dumps(result), utcnow_iso()),
        )
    finally:
        conn.close()

    return result


def extract_identity_signals(result: dict) -> dict:
    """Extract identity linking signals from reverse image result.

    Returns: {
        "platforms": [domain, ...],  # Social platforms carrying image
        "match_count": total sites,
        "strong_signals": [domain, ...],  # TikTok, Instagram, Twitter, etc.
        "weak_signals": [domain, ...],    # Getty, Shutterstock, etc. (stock)
    }
    """
    if "error" in result:
        return {"error": result["error"]}

    sites = result.get("sites", [])
    domains_raw = result.get("domains", [])

    # Extract domains from sites
    domains = {s.get("domain") for s in sites if s.get("domain")}

    # Strong signals: known social platforms
    strong_platforms = {
        "instagram.com",
        "tiktok.com",
        "twitter.com",
        "x.com",
        "facebook.com",
        "threads.net",
        "reddit.com",
        "youtube.com",
        "snapchat.com",
        "pinterest.com",
        "linkedin.com",
    }

    strong = [d for d in domains if any(p in d for p in strong_platforms)]
    weak = [d for d in domains if not any(p in d for p in strong_platforms)]

    return {
        "platforms": list(domains),
        "match_count": len(sites),
        "strong_signals": strong,  # Social platforms
        "weak_signals": weak,      # Stock, aggregators, etc.
        "sites": sites[:10],       # Top 10 matches
    }
