"""Download every photo and video of one public Instagram post."""
from pathlib import Path

import instaloader
import requests


def download_post(shortcode: str, out_dir: Path) -> list[Path]:
    loader = instaloader.Instaloader(
        user_agent="OSINT/1.0", max_connection_attempts=1, request_timeout=30
    )
    post = instaloader.Post.from_shortcode(loader.context, shortcode)
    if post.typename == "GraphSidecar":
        items = [(n.is_video, n.video_url, n.display_url) for n in post.get_sidecar_nodes()]
    else:
        items = [(post.is_video, post.video_url, post.url)]

    folder = out_dir / post.owner_username
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for number, (is_video, video_url, image_url) in enumerate(items, 1):
        suffix = "mp4" if is_video else "jpg"
        path = folder / f"{post.date_utc:%Y-%m-%d}_{shortcode}_{number}.{suffix}"
        response = requests.get(video_url if is_video else image_url, timeout=120)
        response.raise_for_status()
        path.write_bytes(response.content)
        saved.append(path)
    return saved
