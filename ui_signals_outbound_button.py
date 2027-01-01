"""Outbound comments button for Signals tab.

Add to ui/signals.py SignalsTab class:
"""

# In __init__ after other buttons:
self.outbound_btn = QPushButton("Scan outbound comments")
self.outbound_btn.setEnabled(False)

# In top layout:
top.addWidget(self.outbound_btn)

# In signal connections:
self.outbound_btn.clicked.connect(self._scan_outbound)
self.target.currentIndexChanged.connect(
    lambda: self.outbound_btn.setEnabled(
        self.target.currentData() is not None and
        self._platform_supports_outbound()))

# New methods to add to class:

def _platform_supports_outbound(self) -> bool:
    """Check if platform supports outbound comment scanning."""
    text = self.target.currentText()
    platform = text.split(":", 1)[0] if text else ""
    # Only Instagram has outbound comment support currently
    return platform.lower() == "instagram"


def _scan_outbound(self) -> None:
    """Scan target's outbound comments (on-demand)."""
    from tracker import Tracker
    from adapter import NotSupported

    tid = self.target.currentData()
    if tid is None:
        return

    username = self.target.currentText().split(":", 1)[-1]

    self.outbound_btn.setText("Scanning...")
    self.outbound_btn.setEnabled(False)

    try:
        conn = connect(self.db_path)
        try:
            target = conn.execute(
                "SELECT platform, username FROM targets WHERE id=?", (tid,)
            ).fetchone()
        finally:
            conn.close()

        if not target:
            QMessageBox.warning(self, "Error", "Target not found")
            return

        tracker = Tracker(self.db_path, target["platform"], target["username"])

        result = tracker.poll_outbound(max_accounts=20)
        count = result.get("outbound_comments", 0)

        QMessageBox.information(
            self,
            "Scan complete",
            f"Found {count} outbound comments from @{username}",
        )

    except NotSupported as e:
        QMessageBox.warning(self, "Not supported", str(e))
    except Exception as e:
        QMessageBox.critical(
            self, "Scan failed", f"Error scanning outbound comments:\n{e}"
        )
    finally:
        self.outbound_btn.setText("Scan outbound comments")
        self.outbound_btn.setEnabled(self.target.currentData() is not None)
