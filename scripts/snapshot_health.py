"""Record today's per-strategy success rates for the health trend."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adapters.bypass_log import snapshot_health  # noqa: E402
from db import connect, init_db  # noqa: E402

DB = Path(os.environ.get("OSINT_DB", ROOT / "osint.db"))


def run() -> None:
    init_db(DB)
    conn = connect(DB)
    try:
        snapshot_health(conn)
    finally:
        conn.close()
    print("bypass health snapshot saved", flush=True)


if __name__ == "__main__":
    run()
