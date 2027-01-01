"""Variant scanner: generate username variants and scan with Aliens_eye."""
from __future__ import annotations

from PySide6.QtCore import Qt, QThread, pyqtSignal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
)

from identity.variants import username_variants


class VariantScanThread(QThread):
    """Background thread for expensive Aliens_eye scanning."""

    progress = pyqtSignal(str)  # status message
    result = pyqtSignal(dict)   # results dict
    error = pyqtSignal(str)     # error message

    def __init__(self, username: str):
        super().__init__()
        self.username = username

    def run(self):
        """Scan username variants across Aliens_eye sites."""
        try:
            self.progress.emit(f"Generating variants for @{self.username}…")

            # Generate variants
            variants = [self.username] + username_variants(self.username)
            self.progress.emit(f"Generated {len(variants)} variants. Loading sites…")

            # Import here to avoid circular dependency
            try:
                import aliens_eye.api as api
            except ImportError:
                self.error.emit(
                    "Aliens_eye not installed. "
                    "Install with: pip install aliens-eye"
                )
                return

            sites = api.load_sites(exclude_nsfw=True)
            self.progress.emit(
                f"Scanning {len(variants)} variants × {len(sites)} sites…"
            )

            # Scan each variant
            results = {}
            for i, variant in enumerate(variants):
                self.progress.emit(f"Scanning variant {i+1}/{len(variants)}: @{variant}")
                try:
                    results[variant] = api.scan(variant, sites=sites)
                except Exception as e:
                    self.progress.emit(f"Error scanning @{variant}: {str(e)}")
                    results[variant] = []

            self.result.emit(results)
        except Exception as e:
            self.error.emit(f"Scan failed: {str(e)}")


class VariantScanPanel(QWidget):
    """Panel to scan username variants across platforms."""

    def __init__(self, username: str, parent=None):
        super().__init__(parent)
        self.username = username
        self.scan_thread = None

        # Status
        self.status_label = QLabel("Ready to scan variants")
        self.status_label.setStyleSheet("color: #666; font-size: 11px;")

        # Progress
        self.progress = QProgressBar()
        self.progress.setVisible(False)

        # Results list
        self.results_list = QListWidget()

        # Buttons
        self.scan_btn = QPushButton("Scan variants (expensive - 10× API calls)")
        self.scan_btn.setStyleSheet("background: #3b82f6; color: white; padding: 8px;")
        self.scan_btn.clicked.connect(self.start_scan)

        self.clear_btn = QPushButton("Clear results")
        self.clear_btn.clicked.connect(self.results_list.clear)

        buttons = QHBoxLayout()
        buttons.addWidget(self.scan_btn)
        buttons.addWidget(self.clear_btn)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Scan variants of @{username}"))
        layout.addLayout(buttons)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress)
        layout.addWidget(self.results_list)

    def start_scan(self) -> None:
        """Start background variant scan."""
        if self.scan_thread is not None and self.scan_thread.isRunning():
            self.status_label.setText("Scan already in progress…")
            return

        self.scan_btn.setEnabled(False)
        self.results_list.clear()
        self.progress.setVisible(True)

        self.scan_thread = VariantScanThread(self.username)
        self.scan_thread.progress.connect(self._on_progress)
        self.scan_thread.result.connect(self._on_result)
        self.scan_thread.error.connect(self._on_error)
        self.scan_thread.start()

    def _on_progress(self, msg: str) -> None:
        """Update progress message."""
        self.status_label.setText(msg)

    def _on_result(self, results: dict) -> None:
        """Display scan results."""
        self.progress.setVisible(False)
        self.scan_btn.setEnabled(True)
        self.status_label.setText("Scan complete ✓")

        for variant, matches in results.items():
            if matches:
                item_text = f"@{variant}  ({len(matches)} matches)"
                item = QListWidgetItem(item_text)
                item.setForeground(Qt.darkGreen)
                self.results_list.addItem(item)

                # Sub-items: matched sites
                for match in matches:
                    url = match.get("url", "")
                    site = match.get("site", "unknown")
                    sub_text = f"  → {site}"
                    self.results_list.addItem(f"    {sub_text}")
            else:
                item = QListWidgetItem(f"@{variant}  (no matches)")
                item.setForeground(Qt.gray)
                self.results_list.addItem(item)

    def _on_error(self, error: str) -> None:
        """Display error message."""
        self.progress.setVisible(False)
        self.scan_btn.setEnabled(True)
        self.status_label.setText(f"Error: {error}")
        self.results_list.addItem(QListWidgetItem(f"❌ {error}"))
