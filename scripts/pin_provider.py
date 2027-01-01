"""Pin an Instagram target to a paid provider, or unpin it.

usage: pin_provider.py <username> [provider]
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from db import connect, init_db  # noqa: E402
from registry import PROVIDERS  # noqa: E402


def pin(db_path, username: str, provider: str | None) -> str:
    if provider and provider not in PROVIDERS:
        raise SystemExit(f"unknown provider '{provider}', expected one of: {', '.join(PROVIDERS)}")
    init_db(db_path)
    conn = connect(db_path)
    changed = conn.execute(
        "UPDATE targets SET provider_override = ? WHERE platform = 'instagram' AND username = ?",
        (provider, username),
    ).rowcount
    conn.commit()
    conn.close()
    if not changed:
        raise SystemExit(f"no Instagram target named {username}")
    return f"pinned {username} -> {provider}" if provider else f"unpinned {username}"


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    db_path = Path(os.environ.get("OSINT_DB", ROOT / "osint.db"))
    print(pin(db_path, sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None))
