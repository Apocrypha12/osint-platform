"""UI integration for avatar features in signals tab.

Add to ui/signals.py SignalsTab class:
"""

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox

from db import connect
from identity.avatar import reverse_search_urls


class SignalsTabAvatarFeatures:
    """Avatar buttons and handlers for Signals tab."""

    def _add_avatar_buttons(self):
        """Add to __init__ in top row layout."""
        self.refresh_avatars_btn = QPushButton("Refresh avatar cache")
        self.reverse_search_btn = QPushButton("Reverse search avatar")
        self.reverse_search_btn.setEnabled(False)

        top.addWidget(self.refresh_avatars_btn)
        top.addWidget(self.reverse_search_btn)

        self.refresh_avatars_btn.clicked.connect(self._refresh_avatars)
        self.reverse_search_btn.clicked.connect(self._reverse_search)
        self.target.currentIndexChanged.connect(
            lambda: self.reverse_search_btn.setEnabled(self.target.currentData() is not None)
        )

    def _refresh_avatars(self) -> None:
        """Clear avatar cache for re-hashing on next clustering run."""
        conn = connect(self.db_path)
        try:
            # Clear cache across all targets
            conn.execute("UPDATE targets SET avatar_phash=NULL, avatar_phash_url=NULL")
            conn.commit()
        finally:
            conn.close()

        QMessageBox.information(
            self,
            "Avatar Cache",
            "Cache cleared.\n\n"
            "Next clustering run will re-hash all avatars.\n"
            "This is only needed if avatar hashing logic changed.",
        )

    def _reverse_search(self) -> None:
        """Open reverse image search URLs for target's current avatar."""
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

        urls = reverse_search_urls(row["avatar_url"])

        msg = f"Opening reverse search for avatar:\n{row['avatar_url']}\n\n"
        msg += "Engines:\n"
        for name in urls.keys():
            msg += f"• {name.capitalize()}\n"
        msg += "\nReview results manually to find other accounts with same avatar."

        QMessageBox.information(self, "Reverse Search", msg)

        # Open all three engines
        for url in urls.values():
            QDesktopServices.openUrl(QUrl(url))
