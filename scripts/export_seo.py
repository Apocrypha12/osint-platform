"""Export SEO pages to static HTML with sitemap and robots.txt."""
import datetime
import os
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load_env():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            name, found, value = line.partition("=")
            if found and not name.lstrip().startswith("#"):
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


load_env()

import seo_generator  # noqa: E402  (reads SEO_SITE when imported)
from db import connect, init_db  # noqa: E402

DB = Path(os.environ.get("OSINT_DB", ROOT / "osint.db"))
OUT = ROOT / os.environ.get("SEO_OUT", "dist/seo")
SITE = seo_generator.SITE


def main():
    if not SITE:
        print("Set SEO_SITE in .env to your site's address, for example https://example.com")
        return 1
    init_db(DB)
    db = connect(DB)
    OUT.mkdir(parents=True, exist_ok=True)
    slugs, failed = [], 0
    for page in seo_generator.list_all_pages(db):
        slug = page["slug"]
        file = OUT / slug.strip("/") / "index.html"
        try:
            body = seo_generator.render_page(db, slug)
        except ValueError as error:
            failed += 1
            file.unlink(missing_ok=True)
            print(f"  failed {slug}: {error}")
            continue
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(body, encoding="utf-8")
        slugs.append(slug)
        print(f"  wrote {slug}")
    db.close()

    today = datetime.date.today().isoformat()
    urls = "\n".join(f"  <url><loc>{escape(SITE + slug)}/</loc><lastmod>{today}</lastmod></url>" for slug in slugs)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n',
        encoding="utf-8",
    )
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print(f"Exported {len(slugs)} page(s) to {OUT}, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
