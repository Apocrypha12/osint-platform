"""Which accounts sharing a target's username look like the same person, and why.

Compares each page with what the target's own profiles say. The rules follow Helix (MIT, thalha-a9/helix):
a link, email or picture in common is enough on its own; a name or a bio needs one more sign.
Names that only the other page shows are not collected, and payment apps are left out because they show legal names.
"""
import html
import io
import re
import secrets
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx
from PIL import Image, ImageOps, ImageStat

from registry import get_adapter
from scripts import evidence
from scripts.username_dossier import shows_person

PROVIDER = "same_person"
AVATARS = Path(__file__).resolve().parent.parent / "media" / "avatars"
AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:129.0) Gecko/20100101 Firefox/129.0"
PAYMENT_APPS = ("venmo.com", "cash.app", "paypal.com", "paypal.me")
HOMES = {
    "instagram": ("instagram.com",), "threads": ("threads.net", "threads.com"), "tiktok": ("tiktok.com",),
    "snapchat": ("snapchat.com",), "x": ("x.com", "twitter.com"), "facebook": ("facebook.com",),
}
LABELS = {"instagram": "Instagram", "threads": "Threads", "tiktok": "TikTok", "snapchat": "Snapchat", "x": "X", "facebook": "Facebook"}
# Their pages are empty without a browser, so the app's own readers are used.
READERS = ("tiktok", "snapchat", "x")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
EAST_ASIAN = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]{2,}")
TARGET = "is one of your targets"
PICTURE = "same profile picture"
NAME = "shows the same name"
BIO = "has the same bio"
ENOUGH_ALONE = lambda reason: reason not in (NAME, BIO)


def same(reasons) -> bool:
    return any(map(ENOUGH_ALONE, reasons)) or len(set(reasons)) > 1


def key(url: str) -> str:
    """An address without the parts that vary between links to the same page."""
    address = urlsplit(url.lower())
    path = re.sub(r"^/(?:@|add/@?)", "/", address.path).rstrip("/")
    return re.sub(r"^(?:www|m|en)\.", "", address.netloc) + path


def compare(username: str, db=None, folder: Path = AVATARS) -> dict:
    username = username.lower()
    seed = f"username:{username}"
    profiles = [dict(row) for row in db.execute(
        """SELECT t.id, t.platform, p.display_name, p.bio FROM targets t
           JOIN profile_snapshots p ON p.id = (SELECT MAX(id) FROM profile_snapshots WHERE target_id = t.id)
           WHERE LOWER(t.username) = ?""", [username])]
    urls = [row["source"] for row in db.execute(
        "SELECT DISTINCT source FROM evidence_links WHERE seed = ? AND provider != ?", [seed, PROVIDER])]
    if not profiles or not urls:
        return {"compared": 0}
    urls = [u for u in urls if username in u.lower() and not urlsplit(u).netloc.lower().endswith(PAYMENT_APPS)]
    pictures = [h for p in profiles for f in Path(folder).glob(f"avatar_{p['id']}_*") if (h := _hash(f.read_bytes()))]
    own = {f"{home}/{username}" for p in profiles for home in HOMES.get(p["platform"], ())}

    with ThreadPoolExecutor(max_workers=12) as pool:
        pages = dict(zip(urls, pool.map(lambda u: None if key(u) in own else _page(u), urls)))
        reasons = dict(zip(urls, pool.map(lambda u: _reasons(u, pages[u], username, profiles, pictures, own), urls)))
    _follow_links(reasons, pages)
    evidence.record(db, seed, PROVIDER, [
        {"a": seed, "relation": reason, "b": f"account:{url}", "status": "likely", "source": url}
        for url, found in reasons.items() for reason in found])
    return {"compared": sum(page is not None for page in pages.values()), "same": sum(map(same, reasons.values()))}


def _reasons(url, page, username, profiles, pictures, own) -> list:
    here = key(url)
    if here in own:
        return [TARGET]
    bios = [p["bio"] or "" for p in profiles]
    found = []
    if any(_mentions(bio.lower(), here) for bio in bios):
        found.append("is linked in their bio")
    if page is None:
        return found
    text = _plain(page)
    about = f"{_meta(page, 'og:title')}\n{_meta(page, 'og:description')}"
    linked = [o for o in own if o.split("/")[0] not in here and _mentions(text, o)]
    picture = _meta(page, "og:image") or _meta(page, "twitter:image")
    alike = bool(pictures and picture) and _alike(_hash(_download(urljoin(url, picture))), pictures)
    if linked or alike:
        # A site may put the same link or picture on every page, so one for a made-up name must differ.
        made_up = f"zq{secrets.token_hex(6)}"
        other = _page(re.sub(re.escape(username), made_up, url, flags=re.IGNORECASE)) or ""
        linked = [o for o in linked if not _mentions(_plain(other), o.replace(username, made_up))]
        alike = alike and picture not in (_meta(other, "og:image"), _meta(other, "twitter:image"))
    if linked:
        names = sorted({LABELS[platform] for platform, homes in HOMES.items() for o in linked if o.split("/")[0] in homes})
        found.append(f"links to their {' and '.join(names)}")
    if any(email in text for bio in bios for email in EMAIL.findall(bio.lower())):
        found.append("shows the same email")
    if alike:
        found.append(PICTURE)
    if any(_same_name(text, about, p["display_name"] or "", username) for p in profiles):
        found.append(NAME)
    if any(_same_bio(_meta(page, "og:description"), bio) for bio in bios):
        found.append(BIO)
    return found


def _follow_links(reasons: dict, pages: dict) -> None:
    """A page that is theirs, such as a list of links, also speaks for the accounts it links to."""
    queue = [u for u, found in reasons.items() if same(found) and pages[u]]
    while queue:
        source = queue.pop()
        text, site = _plain(pages[source]), urlsplit(source).netloc.removeprefix("www.")
        for url, found in reasons.items():
            if same(found) or key(url).split("/")[0] in site or not _mentions(text, key(url)):
                continue
            found.append(f"is linked from their page on {site}")
            if pages[url]:
                queue.append(url)


def _mentions(text: str, address: str) -> bool:
    host, _, path = address.partition("/")
    return bool(path) and re.search(
        rf"(?<![\w-]){re.escape(host)}/(?:@|add/@?)?{re.escape(path)}(?![\w.-]*\w)", text) is not None


def _same_name(text: str, about: str, name: str, username: str) -> bool:
    return shows_person(text, name, username) or any(part in about for part in EAST_ASIAN.findall(name))


def _same_bio(theirs: str, bio: str) -> bool:
    a, b = (re.sub(r"[\W_]+", " ", t.lower()).strip() for t in (theirs, bio))
    if min(len(a), len(b)) < 20:
        return False
    return a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.8


def _plain(page: str) -> str:
    return html.unescape(page).replace("\\/", "/").replace("\\u002F", "/").replace("%2F", "/").lower()


def _meta(page: str, name: str) -> str:
    for tag in re.findall(r"<meta\s[^>]*>", page):
        if re.search(rf"""(?:property|name)=["']?{re.escape(name)}["'\s/>]""", tag):
            content = re.search(r"""content=(?:"([^"]*)"|'([^']*)')""", tag)
            if content:
                return html.unescape(content[1] or content[2] or "")
    return ""


def _get(url: str):
    try:
        response = httpx.get(url, timeout=10, follow_redirects=True,
                             headers={"User-Agent": AGENT, "Accept-Language": "en-US,en"})
    except (httpx.HTTPError, httpx.InvalidURL):
        return None
    return response if response.status_code == 200 else None


def _page(url: str):
    host, _, handle = key(url).partition("/")
    platform = next((p for p in READERS if host in HOMES[p]), None)
    if platform:
        return _profile_page(platform, handle)
    response = _get(url)
    return response.text if response else None


def _profile_page(platform: str, handle: str):
    """What the app's reader found, written as the page would say it."""
    try:
        reader = get_adapter(platform, Path("sessions"))
        if reader.paid:
            return None
        profile = reader.get_profile(handle)
    except Exception:  # any reader may fail in its own way; then there is nothing to compare
        return None
    parts = {"og:title": profile.display_name, "og:description": profile.bio, "og:image": profile.avatar_url}
    return "".join(f'<meta property="{name}" content="{html.escape(value)}">' for name, value in parts.items() if value)


def _download(url: str):
    response = _get(url)
    return response.content if response else None


def _hash(data):
    """A picture as 256 light-or-dark steps, which survive resizing. None for plain ones, such as default pictures."""
    try:
        picture = ImageOps.exif_transpose(Image.open(io.BytesIO(data or b""))).convert("L")
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    if ImageStat.Stat(picture).stddev[0] < 20:
        return None
    pixels = picture.resize((17, 16), Image.Resampling.LANCZOS).tobytes()
    return [pixels[r * 17 + c] > pixels[r * 17 + c + 1] for r in range(16) for c in range(16)]


def _alike(picture, others) -> bool:
    return picture is not None and any(sum(a != b for a, b in zip(picture, o)) <= 30 for o in others)
