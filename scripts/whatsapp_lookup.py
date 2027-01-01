"""WhatsApp account details for a phone number, through the WhatsApp OSINT API on RapidAPI."""
import os
import re

import httpx

BASE = "https://whatsapp-osint.p.rapidapi.com"
HOST = "whatsapp-osint.p.rapidapi.com"
SECTIONS = {
    "about": ("/about", "GET"),
    "photo": ("/wspic/b64", "GET"),
    "business": ("/bizos", "POST"),
    "devices": ("/devices", "GET"),
    "privacy": ("/privacy", "GET"),
    "full": ("/wspic/dck", "GET"),
}
PHONE = re.compile(r"\+?\d{7,15}")


def lookup(phone: str, section: str) -> dict:
    key = os.environ.get("WHATSAPP_RAPIDAPI_KEY")
    if not key:
        raise ValueError("Add WHATSAPP_RAPIDAPI_KEY to .env to use phone lookups.")
    number = re.sub(r"[\s\-()]", "", phone)
    if not PHONE.fullmatch(number):
        raise ValueError("Enter the number with its country code, such as +15551234567")
    if section not in SECTIONS:
        raise ValueError(f"Unknown section '{section}'")
    path, method = SECTIONS[section]
    headers = {"x-rapidapi-key": key, "x-rapidapi-host": HOST}
    if method == "POST":
        response = httpx.post(BASE + path, headers=headers, json={"phone": number}, timeout=30)
    else:
        response = httpx.get(BASE + path, headers=headers, params={"phone": number}, timeout=30)
    if response.status_code != 200:
        raise ValueError(f"WhatsApp lookup failed ({response.status_code}): {response.text[:200]}")
    try:
        data = response.json()
    except ValueError:
        data = response.text
    return {"section": section, "data": data}
