"""Scrapling client wrapper for OSINT platform."""
from __future__ import annotations
import os
from typing import Optional

try:
    from scrapling import ScraplingClient as _ScraplingClient
except ImportError:
    _ScraplingClient = None


class ScraplingClient:
    """Wrapper around Scrapling for web scraping with proxy rotation."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize ScraplingClient with optional API key from environment."""
        if not _ScraplingClient:
            raise ImportError("scrapling package not installed")

        self.api_key = api_key or os.environ.get("SCRAPLING_API_KEY")
        if self.api_key:
            self._client = _ScraplingClient(api_key=self.api_key)
        else:
            self._client = _ScraplingClient()

    def fetch(self, url: str, **kwargs) -> dict:
        """Fetch URL and return response."""
        return self._client.fetch(url, **kwargs)

    def get(self, url: str, **kwargs) -> str:
        """Fetch URL and return HTML content."""
        response = self.fetch(url, **kwargs)
        return response.get("html", "")
