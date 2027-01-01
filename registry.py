"""Platform adapter registry."""
from adapters.instagram import InstagramAdapter
from adapters.tiktok import TikTokAdapter
from adapters.threads import ThreadsAdapter
from adapters.snapchat import SnapchatAdapter
from adapters.facebook import FacebookAdapter
from adapters.reddit import RedditAdapter
from adapters.x import XAdapter
from adapters.saas import SaasAdapter
from adapters.hikerapi import HikerApiAdapter

SELF_HOSTED = {
    "instagram": InstagramAdapter,
    "tiktok": TikTokAdapter,
    "threads": ThreadsAdapter,
    "snapchat": SnapchatAdapter,
    "facebook": FacebookAdapter,
    "reddit": RedditAdapter,
    "x": XAdapter,
}


# Paid services a single target can be pinned to.
PROVIDERS = {"hikerapi": HikerApiAdapter}


def get_adapter(platform, session_dir, config=None, downloader=None, fallback=False):
    """Get adapter for platform, with SaaS fallback."""
    if fallback and config and config.get("saas"):
        return SaasAdapter(session_dir, config, downloader)
    if platform not in SELF_HOSTED:
        raise ValueError(f"unknown platform: {platform}")
    return SELF_HOSTED[platform](session_dir, config, downloader)
