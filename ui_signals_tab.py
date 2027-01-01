"""Signals tab: timezone, going-dark, re-follows, interactors, shared followers, variants."""
from __future__ import annotations

import asyncio

from pathlib import Path

from PySide6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QPushButton,
    QLabel,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QMessageBox,
    QFileDialog,
)

from analysis.network import shared_followers, top_interactors, list_targets
from analysis.timezone import infer_timezone
from analysis.signals import detect_refollows, days_since_last_post
from analysis.relationships import mutual_engagement
from report import build_report


class VariantsWorker(QThread):
    """Background thread for expensive Aliens_eye variant scanning."""

    done = pyqtSignal(dict)  # results
    failed = pyqtSignal(str)  # error message

    def __init__(self, username: str):
        super().__init__()
        self.username = username

    def run(self) -> None:
        """Scan username variants across Aliens_eye sites."""
        try:
            from identity.resolver import IdentityResolver

            result = asyncio.run(IdentityResolver().scan_variants(self.username))
            self.done.emit(result)
        except Exception as e:
            self.failed.emit(str(e))


class SignalsTab(QWidget):
    """All-in-one signals panel: timezone, going-dark, re-follows, shared followers, variants."""

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._worker: VariantsWorker | None = None

        # Target selection
        self.target = QComboBox()
        self.run_btn = QPushButton("Run signals")
        self.variants_btn = QPushButton("Scan username variants")
        self.report_btn = QPushButton("Generate report")
        self.variants_btn.setEnabled(False)
        self.report_btn.setEnabled(False)

        # Results widgets
        self.tz_label = QLabel("—")
        self.dark_label = QLabel("—")
        self.refollow_list = QListWidget()
        self.interactor_list = QListWidget()
        self.mutual_label = QLabel("—")

        # Shared followers
        self.other = QComboBox()
        self.shared_btn = QPushButton("Find shared followers")
        self.shared_list = QListWidget()

        # Top row: target selector + buttons
        top = QHBoxLayout()
        top.addWidget(QLabel("Target:"))
        top.addWidget(self.target)
        top.addWidget(self.run_btn)
        top.addWidget(self.report_btn)
        top.addWidget(self.variants_btn)
        top.addStretch()

        # Results groups
        body = QWidget()
        body_layout = QVBoxLayout(body)

        # Timezone group
        tz_group = QGroupBox("🌍 Timezone")
        QVBoxLayout(tz_group).addWidget(self.tz_label)

        # Going-dark group
        dark_group = QGroupBox("⚠️  Activity Status")
        QVBoxLayout(dark_group).addWidget(self.dark_label)

        # Re-follows group
        refollow_group = QGroupBox("🔄 Re-follows")
        QVBoxLayout(refollow_group).addWidget(self.refollow_list)

        # Top interactors group
        interactor_group = QGroupBox("💬 Top Commenters")
        QVBoxLayout(interactor_group).addWidget(self.interactor_list)

        # Shared followers group
        shared_group = QGroupBox("👥 Shared Followers (Link Burners)")
        shared_layout = QVBoxLayout(shared_group)
        shared_row = QHBoxLayout()
        shared_row.addWidget(QLabel("Compare with:"))
        shared_row.addWidget(self.other)
        shared_row.addWidget(self.shared_btn)
        shared_row.addStretch()
        shared_layout.addLayout(shared_row)
        shared_layout.addWidget(self.shared_list)

        # Mutual engagement group
        mutual_group = QGroupBox("🔄 Mutual Engagement (Strongest Signal)")
        QVBoxLayout(mutual_group).addWidget(self.mutual_label)

        for group in (tz_group, dark_group, refollow_group, interactor_group, shared_group, mutual_group):
            body_layout.addWidget(group)
        body_layout.addStretch()

        # Scrollable results area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)

        # Main layout
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(scroll)

        # Signals
        self.run_btn.clicked.connect(self._run_signals)
        self.shared_btn.clicked.connect(self._run_shared)
        self.report_btn.clicked.connect(self._generate_report)
        self.variants_btn.clicked.connect(self._run_variants)
        self.target.currentIndexChanged.connect(self._on_target_changed)

        self.reload_targets()

    def reload_targets(self) -> None:
        """Reload target dropdown lists."""
        targets = list_targets(self.db_path)
        for combo in (self.target, self.other):
            combo.clear()
            for t in targets:
                label = f"{t['platform']}:{t['username']}"
                combo.addItem(label, t["id"])

    def _on_target_changed(self) -> None:
        """Enable action buttons when target selected."""
        enabled = self.target.currentData() is not None
        self.report_btn.setEnabled(enabled)
        self.variants_btn.setEnabled(enabled)

    def _run_signals(self) -> None:
        """Run cheap checks: timezone, going-dark, re-follows, interactors."""
        tid = self.target.currentData()
        if tid is None:
            return

        # Timezone
        tz = infer_timezone(self.db_path, tid)
        if tz is not None:
            tz_str = f"UTC{tz:+d}"
            self.tz_label.setText(f"🌍 {tz_str}")
        else:
            self.tz_label.setText("unknown (insufficient post data)")

        # Going-dark
        days = days_since_last_post(self.db_path, tid)
        if days is None:
            self.dark_label.setText("No posts found")
        elif days > 30:
            self.dark_label.setText(f"🔴 SILENT {days} days — possible takeover/deletion")
        elif days > 14:
            self.dark_label.setText(f"🟡 Quiet {days} days — reduced activity")
        else:
            self.dark_label.setText(f"🟢 Active — last post {days} days ago")

        # Re-follows
        self.refollow_list.clear()
        refollows = detect_refollows(self.db_path, tid)
        for rf in refollows:
            username = rf.get("username") or rf.get("user_id")
            when = rf.get("refollowed_at", "")[:16]
            item = QListWidgetItem(f"@{username} — {when}")
            self.refollow_list.addItem(item)
        if not refollows:
            self.refollow_list.addItem(QListWidgetItem("(none detected)"))

        # Top interactors
        self.interactor_list.clear()
        interactors = top_interactors(self.db_path, tid)
        for actor in interactors:
            username = actor.get("author_username") or actor.get("author_id")
            count = actor.get("interactions", 0)
            item = QListWidgetItem(f"@{username} — {count} comments")
            self.interactor_list.addItem(item)
        if not interactors:
            self.interactor_list.addItem(QListWidgetItem("(no recent commenters)"))

        # Mutual engagement (strongest signal)
        mutual = mutual_engagement(self.db_path, tid)
        count = len(mutual)
        if count > 0:
            self.mutual_label.setText(f"🔄 {count} account(s) with two-way engagement")
        else:
            self.mutual_label.setText("none (run 'Scan outbound comments' first)")

    def _run_shared(self) -> None:
        """Find shared followers between two targets."""
        a_id = self.target.currentData()
        b_id = self.other.currentData()

        self.shared_list.clear()

        if a_id is None or b_id is None or a_id == b_id:
            return

        followers = shared_followers(self.db_path, a_id, b_id)
        for follower in followers:
            username = follower.get("username") or follower.get("user_id")
            user_id = follower.get("user_id")
            label = f"@{username}  ({user_id})"
            self.shared_list.addItem(QListWidgetItem(label))

        if not followers:
            self.shared_list.addItem(QListWidgetItem("(no shared followers)"))

    def _run_variants(self) -> None:
        """Start background variant scan."""
        tid = self.target.currentData()
        if tid is None:
            return

        # Extract username from combo display text
        display = self.target.currentText()
        username = display.split(":", 1)[-1] if ":" in display else display

        self.variants_btn.setEnabled(False)
        self.variants_btn.setText("Scanning… (may take 1-2 minutes)")

        self._worker = VariantsWorker(username)
        self._worker.done.connect(self._variants_done)
        self._worker.failed.connect(self._variants_failed)
        self._worker.start()

    def _variants_done(self, result: dict) -> None:
        """Handle variant scan completion."""
        self.variants_btn.setText("Scan username variants")
        self.variants_btn.setEnabled(True)

        # Count hits from Aliens_eye results
        hits = 0
        for variant, report in result.items():
            sites = report.get("report", {}).get("sites", {})
            for site_result in sites.values():
                if site_result.get("status") == "Found":
                    hits += 1

        msg = (
            f"Scanned {len(result)} username variants across Aliens_eye.\n"
            f"Found {hits} matches.\n\n"
            f"Results written to identity_links table."
        )
        QMessageBox.information(self, "Variant Scan Complete", msg)

    def _variants_failed(self, error: str) -> None:
        """Handle variant scan error."""
        self.variants_btn.setText("Scan username variants")
        self.variants_btn.setEnabled(True)
        QMessageBox.warning(
            self,
            "Variant Scan Failed",
            f"Could not scan variants:\n{error}\n\n"
            f"Ensure Aliens_eye is installed: pip install aliens-eye",
        )

    def _generate_report(self) -> None:
        """Generate and export standalone HTML report."""
        tid = self.target.currentData()
        if tid is None:
            return

        username = self.target.currentText().split(":", 1)[-1]

        # File save dialog
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save report",
            f"report_{username}.html",
            "HTML (*.html)",
        )
        if not path:
            return

        # Generate report
        try:
            out_path = build_report(self.db_path, tid, Path(path))
        except Exception as e:
            QMessageBox.warning(self, "Report failed", str(e))
            return

        # Success
        QMessageBox.information(self, "Report saved", f"Saved to:\n{out_path}")

        # Open in browser
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(out_path)))
