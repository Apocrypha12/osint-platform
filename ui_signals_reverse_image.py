"""UI integration for Yandex CBIR reverse image search in Signals tab.

Add to ui/signals.py SignalsTab class:
"""

import os
from PySide6.QtWidgets import QMessageBox

from db import connect
from identity.reverse_image import cached_reverse_search, extract_identity_signals


class SignalsTabReverseImage:
    """Reverse image search button for Signals tab."""

    def _add_reverse_image_button(self):
        """Add to __init__ in top row layout."""
        self.reverse_image_btn = QPushButton("Reverse image search")
        self.reverse_image_btn.setEnabled(False)

        top.addWidget(self.reverse_image_btn)
        self.reverse_image_btn.clicked.connect(self._reverse_image_search)
        self.target.currentIndexChanged.connect(
            lambda: self.reverse_image_btn.setEnabled(self.target.currentData() is not None)
        )

    def _reverse_image_search(self) -> None:
        """Query Yandex CBIR reverse image search (75 credits per unique image)."""
        tid = self.target.currentData()
        if tid is None:
            return

        # Get target's current avatar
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

        # Check for API key
        api_key = os.environ.get("SCRAPINGBEE_API_KEY")
        if not api_key:
            QMessageBox.warning(
                self,
                "API Key Missing",
                "SCRAPINGBEE_API_KEY environment variable not set.\n\n"
                "Sign up at scrapingbee.com and set the key to enable reverse image search.",
            )
            return

        # Query with cache
        try:
            result = cached_reverse_search(
                self.db_path, tid, row["avatar_url"], api_key
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Reverse search failed: {e}")
            return

        # Show results
        if "error" in result:
            QMessageBox.warning(
                self, "No Results", f"Reverse image search: {result['error']}"
            )
            return

        # Extract signals
        signals = extract_identity_signals(result)

        # Build display
        msg = f"Yandex CBIR Results for Avatar\n\n"
        msg += f"Total matches: {signals.get('match_count', 0)} site(s)\n\n"

        if signals.get("strong_signals"):
            msg += "🔥 Social Platforms Found:\n"
            for domain in signals["strong_signals"][:5]:
                msg += f"  • {domain}\n"

        if signals.get("weak_signals"):
            msg += (
                f"\nOther domains ({len(signals['weak_signals'])} total):\n"
                f"  Stock photos, aggregators, archives"
            )

        if result.get("ocr"):
            msg += f"\n📄 Text in image: {result['ocr'][:100]}"

        msg += (
            f"\n\nCache: Will reuse this result on next lookup (same image, same target).\n"
            f"Cost: 75 ScrapingBee credits per unique image."
        )

        QMessageBox.information(self, "Reverse Image Search", msg)

        # Optionally show full details in a more elaborate dialog (future)
        if signals.get("sites"):
            print("Top matches:")
            for site in signals["sites"]:
                print(f"  {site.get('domain')} — {site.get('title')}")
