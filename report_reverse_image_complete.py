"""Complete reverse image integration: reports + UI buttons.

Add to report.py and ui/signals.py:
"""

import html
import json
import os
from PySide6.QtWidgets import QMessageBox, QCheckBox, QFileDialog

from db import connect
from identity.reverse_image import cached_reverse_search


# ============= REPORT GENERATION =============

def _reverse_section_case(rows) -> str:
    """Build reverse image section for CASE reports.

    Aggregates reverse image results from all targets in the case.
    Labeled by platform:username.
    """
    if not rows:
        return "<p><i>No reverse image results cached</i></p>"

    parts = []
    for r in rows:
        try:
            data = json.loads(r["result_json"])
        except Exception:
            continue

        if "error" in data:
            parts.append(f"<p><b>Error:</b> {html.escape(data['error'])}</p>")
            continue

        sites = data.get("sites", [])
        tags = data.get("tags", [])
        ocr_data = data.get("ocr", {}) or {}
        ocr_text = ocr_data.get("plainText", "") if isinstance(ocr_data, dict) else ""

        # Header: platform:username — image_url
        label = f"{html.escape(r['platform'])}:{html.escape(r['username'])}"
        image_url = r["image_url"]
        if len(image_url) > 60:
            image_url = image_url[:57] + "..."
        parts.append(f"<h4>{label} — {html.escape(image_url)}</h4>")

        # Metadata
        fetched = r["fetched_at"][:10] if r["fetched_at"] else "unknown"
        parts.append(f"<p><small>Fetched: {html.escape(fetched)}</small></p>")

        # Tags
        if tags:
            tag_str = ", ".join(str(t) for t in tags[:10])
            parts.append(f"<p><b>Tags:</b> <code>{html.escape(tag_str)}</code></p>")

        # OCR
        if ocr_text:
            truncated = ocr_text[:500]
            if len(ocr_text) > 500:
                truncated += "..."
            parts.append(f"<p><b>OCR:</b> {html.escape(truncated)}</p>")

        # Sites
        if sites:
            parts.append(f"<p><b>Matches ({len(sites)} total):</b></p>")
            parts.append("<ul>")
            for s in sites[:20]:
                url = s.get("url", "")
                title = s.get("title", "untitled")
                domain = s.get("domain", "")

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


# In report.py build_case_report():
#
# reverse = conn.execute(
#     "SELECT r.image_url, r.result_json, r.fetched_at, t.platform, t.username "
#     "FROM reverse_image_results r "
#     "JOIN targets t ON t.id = r.target_id "
#     "JOIN case_targets ct ON ct.target_id = t.id "
#     "WHERE ct.case_id = ? ORDER BY r.fetched_at DESC LIMIT 20",
#     (case_id,),
# ).fetchall()
#
# parts.extend([
#     "<h2>🔍 Reverse Image Matches</h2>",
#     "<p>Avatar analysis across case targets via Yandex CBIR.</p>",
#     _reverse_section_case(reverse),
# ])


# ============= UI BUTTONS =============

class SignalsTabReverseImageReportIntegration:
    """Reverse image buttons for report generation."""

    def _add_reverse_image_ui(self):
        """Add to __init__ in top row layout."""
        self.reverse_btn = QPushButton("Run reverse search")
        self.reverse_checkbox = QCheckBox("Reverse search before report")
        self.reverse_checkbox.setChecked(False)

        top.addWidget(self.reverse_btn)
        top.addWidget(self.reverse_checkbox)

        self.reverse_btn.clicked.connect(self._run_reverse_search)
        self.target.currentIndexChanged.connect(
            lambda: self.reverse_btn.setEnabled(self.target.currentData() is not None)
        )

    def _run_reverse_search(self) -> None:
        """Manual button: run reverse search for current target."""
        tid = self.target.currentData()
        if tid is None:
            return

        conn = connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT avatar_url FROM targets WHERE id=?", (tid,)
            ).fetchone()
        finally:
            conn.close()

        if not row or not row["avatar_url"]:
            QMessageBox.warning(self, "No Avatar", "Target has no avatar URL")
            return

        api_key = os.environ.get("SCRAPINGBEE_API_KEY")
        if not api_key:
            QMessageBox.warning(
                self,
                "API Key Missing",
                "SCRAPINGBEE_API_KEY not set.\n\n"
                "Sign up at scrapingbee.com and set environment variable.",
            )
            return

        try:
            result = cached_reverse_search(
                self.db_path, tid, row["avatar_url"], api_key
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Reverse search failed: {e}")
            return

        if "error" in result:
            QMessageBox.warning(self, "No Results", result["error"])
            return

        sites = result.get("sites", [])
        QMessageBox.information(
            self,
            "Reverse Search",
            f"✅ {len(sites)} site match(es) cached.\n\n"
            f"Results will appear in the next generated report.",
        )

    def _generate_report(self) -> None:
        """Generate report, optionally running reverse search first."""
        tid = self.target.currentData()
        if tid is None:
            return

        # Optional: populate reverse-image cache before report
        if self.reverse_checkbox.isChecked():
            api_key = os.environ.get("SCRAPINGBEE_API_KEY")
            if api_key:
                conn = connect(self.db_path)
                try:
                    row = conn.execute(
                        "SELECT avatar_url FROM targets WHERE id=?", (tid,)
                    ).fetchone()
                finally:
                    conn.close()

                if row and row["avatar_url"]:
                    try:
                        cached_reverse_search(
                            self.db_path, tid, row["avatar_url"], api_key
                        )
                    except Exception:
                        # Best-effort — report still generates
                        pass

        # Generate report
        path, _ = QFileDialog.getSaveFileName(
            self, "Save report", "report.html", "HTML (*.html)"
        )
        if path:
            # Call build_report(self.db_path, tid, path)
            pass
