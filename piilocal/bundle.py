"""Zip export with a manifest and a purpose banner."""
import json
import zipfile
from datetime import datetime, timezone

BANNER = """\
Generated {at}
Purpose: {purpose}
Not a Consumer Reporting Agency. Not for FCRA-regulated decisions
(employment, credit, insurance, tenancy) without independent verification.
"""


def build(out, data, purpose="self-research", redact=False):
    """Export intelligence bundle to ZIP with manifest."""
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("MANIFEST.txt", BANNER.format(at=stamp, purpose=purpose))
        if isinstance(data, dict):
            z.writestr("data.json", json.dumps(data, indent=2))
        elif isinstance(data, list):
            for i, item in enumerate(data):
                z.writestr(f"item_{i}.json", json.dumps(item, indent=2))
    return out
