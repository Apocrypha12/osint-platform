"""Reverse image results integration into HTML reports.

Add to report.py:
"""

import html
import json


def _reverse_image_section(rows) -> str:
    """Build HTML section for reverse image search results.

    One block per unique image — shows sites, tags, OCR text.
    Capped at 20 site matches per image and 500 chars OCR.
    """
    if not rows:
        return "<p><i>No reverse image searches cached</i></p>"

    parts = []
    for r in rows:
        try:
            data = json.loads(r["result_json"])
        except Exception:
            # Skip malformed rows
            continue

        if "error" in data:
            parts.append(f"<p><b>Error:</b> {html.escape(data['error'])}</p>")
            continue

        sites = data.get("sites", [])
        tags = data.get("tags", [])
        ocr_data = data.get("ocr", {}) or {}
        ocr_text = ocr_data.get("plainText", "") if isinstance(ocr_data, dict) else ""

        # Image URL (truncated if too long)
        image_url = r["image_url"]
        if len(image_url) > 80:
            image_url = image_url[:77] + "..."
        parts.append(f"<h4>Image: {html.escape(image_url)}</h4>")

        # Metadata
        fetched = r["fetched_at"][:10] if r["fetched_at"] else "unknown"
        parts.append(f"<p><small>Fetched: {html.escape(fetched)}</small></p>")

        # Tags (Yandex categories)
        if tags:
            tag_str = ", ".join(str(t) for t in tags[:10])
            parts.append(f"<p><b>Tags:</b> <code>{html.escape(tag_str)}</code></p>")

        # OCR text
        if ocr_text:
            truncated = ocr_text[:500]
            if len(ocr_text) > 500:
                truncated += "..."
            parts.append(f"<p><b>OCR:</b> {html.escape(truncated)}</p>")

        # Site matches
        if sites:
            parts.append(f"<p><b>Matches ({len(sites)} total, showing first 20):</b></p>")
            parts.append("<ul>")
            for s in sites[:20]:
                url = s.get("url", "")
                title = s.get("title", "untitled")
                domain = s.get("domain", "")

                # Build link
                if url:
                    parts.append(
                        f'<li><a href="{html.escape(url)}" target="_blank">'
                        f"{html.escape(title)}</a>"
                    )
                else:
                    parts.append(f"<li>{html.escape(title)}")

                if domain:
                    parts.append(f" <small>({html.escape(domain)})</small>")
                parts.append("</li>")

            parts.append("</ul>")
        else:
            parts.append("<p><i>no site matches</i></p>")

        parts.append("<hr>")

    return "".join(parts)


# In build_report(), add this to the report parts list:
#
# reverse_images = conn.execute(
#     "SELECT image_url, result_json, fetched_at FROM reverse_image_results "
#     "WHERE target_id=? ORDER BY fetched_at DESC LIMIT 10",
#     (target_id,),
# ).fetchall()
#
# parts.extend([
#     "<h2>🔍 Reverse Image Matches</h2>",
#     "<p>Avatar analysis via Yandex CBIR. Shows where avatar appears across web.</p>",
#     _reverse_image_section(reverse_images),
# ])
