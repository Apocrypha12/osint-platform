"""Capability flag for outbound comments scanning.

Add to adapter.py Capability enum:
    OUTBOUND_COMMENTS = auto()

Add to adapters/instagram.py capabilities tuple:
    capabilities = (... | Capability.OUTBOUND_COMMENTS)
"""

# In adapter.py — add to Capability(Flag):
OUTBOUND_COMMENTS = "auto()"

# In adapters/instagram.py — add to capabilities:
# capabilities = (... | Capability.OUTBOUND_COMMENTS)
