"""No-login profile lookups through two third-party Instagram libraries."""
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import certifi


def _root() -> Path:
    # The frozen scheduler unpacks its modules elsewhere; php/ sits next to the exe.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def _find_php():
    found = os.environ.get("PHP_PATH") or shutil.which("php")
    if found:
        return found
    # A program started before PHP was installed does not have it on PATH yet.
    pattern = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages",
                           "PHP.PHP*", "php.exe")
    return next(iter(glob.glob(pattern)), None)


def try_php_scraper(username, session=None):
    """postaddictme/instagram-php-scraper, run as a subprocess."""
    def failed(error):
        return {"ok": False, "strategy": "php_scraper", "error": error}

    php = _find_php()
    if not php:
        return failed("PHP is not installed")
    done = subprocess.run(
        [php, "-d", f"extension_dir={Path(php).resolve().parent / 'ext'}",
         "-d", "extension=curl", "-d", "extension=openssl", "-d", "extension=mbstring",
         "-d", f"curl.cainfo={certifi.where()}", "-d", "display_errors=stderr",
         str(_root() / "php" / "lookup.php"), username],
        stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=60,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        result = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return failed((done.stderr or done.stdout).strip()[:200] or f"PHP exited with {done.returncode}")
    return {"strategy": "php_scraper", **result}


def try_private_api_web(username, session=None):
    """ping/instagram_private_api, web client."""
    from instagram_web_api import Client, ClientError

    class AnonymousClient(Client):
        def init(self):
            try:
                super().init()
            except ClientError as error:
                # Instagram no longer sends rhx_gis; the library gives up without it.
                if "rhx_gis" not in str(error):
                    raise

    user = AnonymousClient(timeout=15).user_info2(username)
    return {"ok": True, "strategy": "private_api_web", "user": user}
