"""Final polished report generation with QSettings persistence.

Replace _generate_report in ui/signals.py:
"""

import os
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, QSettings
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QMessageBox,
    QCheckBox,
    QFileDialog,
)

from db import connect
from identity.reverse_image import cached_reverse_search


def _generate_report(self) -> None:
    """Generate report with reverse search option (persisted user preference)."""
    tid = self.target.currentData()
    if tid is None:
        return

    # Load user preferences
    settings = QSettings("Venice", "OSINT")
    run_reverse_default = settings.value("report/run_reverse_search", False, type=bool)
    last_save_dir = settings.value("report/last_save_dir", "", type=str)

    # Show confirmation dialog
    msg = QMessageBox(self)
    msg.setWindowTitle("Generate Report")
    msg.setText(
        "Generate report for this target?\n\n"
        "Includes: timeline, network, identity matches, anomalies, evidence chain."
    )

    cb = QCheckBox("Run reverse image search first (75 ScrapingBee credits)")
    cb.setChecked(run_reverse_default)

    # Info about reverse search
    api_key = os.environ.get("SCRAPINGBEE_API_KEY")
    if not api_key:
        cb.setEnabled(False)
        cb.setText("Run reverse image search first (SCRAPINGBEE_API_KEY not set)")

    msg.setCheckBox(cb)
    msg.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)

    if msg.exec() != QMessageBox.Ok:
        return

    # Save user preference
    settings.setValue("report/run_reverse_search", cb.isChecked())

    # Run reverse search if checked
    if cb.isChecked() and api_key:
        conn = connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT avatar_url FROM targets WHERE id=?", (tid,)
            ).fetchone()
        finally:
            conn.close()

        if row and row["avatar_url"]:
            try:
                cached_reverse_search(self.db_path, tid, row["avatar_url"], api_key)
            except Exception as e:
                QMessageBox.warning(
                    self, "Reverse search failed", f"Report will generate without it.\n{e}"
                )

    # File save dialog (remember last directory)
    username = self.target.currentText().split(":", 1)[-1]
    default_filename = f"report_{username}.html"

    path, _ = QFileDialog.getSaveFileName(
        self,
        "Save Report",
        str(Path(last_save_dir) / default_filename) if last_save_dir else default_filename,
        "HTML (*.html)",
    )

    if not path:
        return

    # Save directory preference
    settings.setValue("report/last_save_dir", str(Path(path).parent))

    # Generate report
    try:
        from report import build_report

        out = build_report(self.db_path, tid, Path(path))
    except Exception as e:
        QMessageBox.critical(
            self, "Report generation failed", f"Could not generate report:\n{e}"
        )
        return

    # Success
    QMessageBox.information(
        self,
        "Report saved",
        f"✅ Report saved to:\n{out}\n\nOpening in browser...",
    )

    # Open in browser
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(out)))
