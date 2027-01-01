"""run_scheduler.py updates to support X adapter.

In adapter_factory():
"""

def adapter_factory(platform: str, session_dir: str):
    """Create adapter by platform with credentials from environment."""
    config = {}

    if platform == "instagram":
        config = {
            "username": os.getenv("INSTAGRAM_USERNAME"),
            "password": os.getenv("INSTAGRAM_PASSWORD"),
        }
        return InstagramAdapter(session_dir, config, downloader)

    elif platform == "tiktok":
        # ... other adapters ...
        pass

    elif platform == "x":
        config = {
            "bearer_token": os.getenv("X_BEARER_TOKEN"),
        }
        return XAdapter(session_dir, config, downloader)

    # ... etc ...


# CLI additions (already in run_scheduler.py):
# These remain the same, X inherits existing flags:
# --add              Add target to schedule
# --interval HOURS   Override polling interval
# --db PATH          Database path
# --once             Run once and exit
# --skip-preflight   Skip validation

# Example usage:
# python run_scheduler.py --add x @username --db osint.db
# python run_scheduler.py --once --db osint.db  # runs all platforms once
