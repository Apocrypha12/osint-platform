"""Download every photo and video of one public Instagram post."""
from pathlib import Path

import instaloader
import requests


def media_items(post: instaloader.Post) -> list[tuple[bool, str]]:
    """(is_video, url) for every photo and video in the post, in order."""
    if post.typename == "GraphSidecar":
        return [
            (n.is_video, n.video_url if n.is_video else n.display_url)
            for n in post.get_sidecar_nodes()
        ]
    return [(post.is_video, post.video_url if post.is_video else post.url)]


def post_files(shortcode: str) -> dict:
    """The owner of a post and the address and file name of each photo and video in it."""
    loader = instaloader.Instaloader(
        user_agent="OSINT/1.0", max_connection_attempts=1, request_timeout=30
    )
    try:
        post = instaloader.Post.from_shortcode(loader.context, shortcode)
        return {
            "owner": post.owner_username,
            "files": [
                {"url": url, "name": f"{post.date_utc:%Y-%m-%d}_{shortcode}_{number}.{'mp4' if is_video else 'jpg'}"}
                for number, (is_video, url) in enumerate(media_items(post), 1)
            ],
        }
    except instaloader.InstaloaderException as error:
        raise ValueError(str(error))


def download_post(shortcode: str, out_dir: Path) -> list[Path]:
    post = post_files(shortcode)
    folder = out_dir / post["owner"]
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for file in post["files"]:
        path = folder / file["name"]
        response = requests.get(file["url"], timeout=120)
        response.raise_for_status()
        path.write_bytes(response.content)
        saved.append(path)
    return saved
