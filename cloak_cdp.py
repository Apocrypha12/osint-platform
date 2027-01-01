"""CloakBrowser CDP wrapper for OSINT platform."""
from __future__ import annotations
import os
from contextlib import contextmanager
from typing import Optional, Generator


@contextmanager
def cloak_cdp_sync(
    license_key: Optional[str] = None,
    **kwargs
) -> Generator[object, None, None]:
    """Context manager for CloakBrowser CDP session."""
    license_key = license_key or os.environ.get("CLOAKBROWSER_LICENSE_KEY")

    if not license_key:
        raise ValueError("CloakBrowser license key required (set CLOAKBROWSER_LICENSE_KEY)")

    try:
        from cloakbrowser import BrowserClient
    except ImportError:
        raise ImportError("cloakbrowser package not installed")

    # Create browser client with license key
    client = BrowserClient(license_key=license_key, **kwargs)

    try:
        yield client
    finally:
        # Cleanup
        if hasattr(client, 'close'):
            client.close()
