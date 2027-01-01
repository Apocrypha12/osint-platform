"""Custom report generation dialog with reverse image opt-in.

Replace _generate_report in ui/signals.py with this:
"""

import os
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QCheckBox,
    QPushButton,
    QFileDialog,
    QMessageBox,
)

from db import connect
from identity.reverse_image import cached_reverse_search


class ReportDialog(QDialog):
    """Report generation dialog with optional reverse image search."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Generate Report")
        self.setMinimumWidth(400)
        self.result_checked = False

        layout = QVBoxLayout(self)

        # Title
        title = QLabel("<b>Generate report for this target?</b>")
        layout.addWidget(title)

        # Info
        info = QLabel(
            "The report includes:\n"
            "• Profile metadata and timeline\n"
            "• Network analysis (followers, co-commenters)\n"
            "• Identity matches (confidence scores)\n"
            "• Anomalies and signals\n"
            "• Evidence chain (audit trail)"
        )
        info.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(info)

        # Separator
        layout.addSpacing(10)

        # Reverse search checkbox
        self.reverse_cb = QCheckBox("Run reverse image search first")
        self.reverse_cb.setChecked(False)

        reverse_info = QLabel(
            "Query Yandex CBIR to find where avatar appears across web.\n"
            "Cost: 75 ScrapingBee credits per unique image (cached after first run).\n"
            "Results appear in report."
        )
        reverse_info.setStyleSheet("color: #666; font-size: 10px; margin-left: 20px;")

        reverse_layout = QVBoxLayout()
        reverse_layout.addWidget(self.reverse_cb)
        reverse_layout.addWidget(reverse_info)
        reverse_box = QWidget()
        reverse_box.setLayout(reverse_layout)
        layout.addWidget(reverse_box)

        # Warning if no API key
        self.api_key = os.environ.get("SCRAPINGBEE_API_KEY")
        if not self.api_key:
            warning = QLabel("⚠️ SCRAPINGBEE_API_KEY not set — reverse search unavailable")
            warning.setStyleSheet("color: #d00; font-size: 10px;")
            layout.addWidget(warning)
            self.reverse_cb.setEnabled(False)

        layout.addSpacing(10)

        # Buttons
        button_layout = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        ok_btn = QPushButton("Generate Report")
        ok_btn.setDefault(True)

        cancel_btn.clicked.connect(self.reject)
        ok_btn.clicked.connect(self.accept)

        button_layout.addStretch()
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(ok_btn)
        layout.addLayout(button_layout)

    def is_reverse_search_checked(self) -> bool:
        """Whether user checked reverse search box."""
        return self.reverse_cb.isChecked() and self.api_key is not None


def show_report_dialog(parent) -> tuple[bool, bool]:
    """Show report dialog. Returns (ok_clicked, reverse_checked)."""
    dialog = ReportDialog(parent)
    ok = dialog.exec() == QDialog.Accepted
    return ok, dialog.is_reverse_search_checked()


# In ui/signals.py, replace _generate_report:

def _generate_report(self) -> None:
    """Generate report with optional reverse image search."""
    tid = self.target.currentData()
    if tid is None:
        return

    # Show dialog
    ok, run_reverse = show_report_dialog(self)
    if not ok:
        return

    # Optional: run reverse search before generating report
    if run_reverse:
        conn = connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT avatar_url FROM targets WHERE id=?", (tid,)
            ).fetchone()
        finally:
            conn.close()

        if row and row["avatar_url"]:
            api_key = os.environ.get("SCRAPINGBEE_API_KEY")
            if api_key:
                try:
                    cached_reverse_search(
                        self.db_path, tid, row["avatar_url"], api_key
                    )
                except Exception as e:
                    QMessageBox.warning(
                        self, "Reverse search failed", f"Still generating report...\n{e}"
                    )

    # Save location
    username = self.target.currentText().split(":", 1)[-1]
    path, _ = QFileDialog.getSaveFileName(
        self, "Save report", f"report_{username}.html", "HTML (*.html)"
    )
    if not path:
        return

    # Generate report
    try:
        from report import build_report

        out = build_report(self.db_path, tid, Path(path))
    except Exception as e:
        QMessageBox.critical(self, "Report generation failed", str(e))
        return

    # Success
    QMessageBox.information(self, "Report saved", f"Saved to:\n{out}")

    # Open in browser
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(out)))
