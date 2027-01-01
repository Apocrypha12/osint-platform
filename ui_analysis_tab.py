"""Analysis tab: network analysis, signals, and inference results."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QLabel,
    QListWidget,
    QListWidgetItem,
)

from ui_network_panel import SharedFollowersPanel, TopInteractorsPanel
from analysis.signals import detect_refollows, days_since_last_post
from analysis.timezone import infer_timezone


class AnalysisTab(QWidget):
    """Multi-tab analysis panel for network and behavioral signals."""

    def __init__(self, db_path, target_id: int | None = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.target_id = target_id

        tabs = QTabWidget()

        # Tab 1: Network analysis
        tabs.addTab(SharedFollowersPanel(db_path), "Shared Followers")
        tabs.addTab(TopInteractorsPanel(db_path, target_id), "Top Commenters")

        # Tab 2: Signals (re-follows, going-dark)
        signals_tab = self._build_signals_tab()
        tabs.addTab(signals_tab, "Signals")

        layout = QVBoxLayout(self)
        layout.addWidget(tabs)

        self.signals_list = signals_tab.findChild(QListWidget)
        if target_id:
            self.refresh_signals()

    def _build_signals_tab(self) -> QWidget:
        """Build signals tab with re-follows and going-dark info."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Re-follows section
        layout.addWidget(QLabel("Re-follows (follow → unfollow → follow)"))
        refollows_list = QListWidget()
        layout.addWidget(refollows_list)

        # Going-dark section
        layout.addWidget(QLabel("Activity Status"))
        status_list = QListWidget()
        layout.addWidget(status_list)

        # Store refs for update
        widget.refollows_list = refollows_list
        widget.status_list = status_list

        return widget

    def set_target(self, target_id: int) -> None:
        """Load analysis for a target."""
        self.target_id = target_id
        self.refresh_signals()

    def refresh_signals(self) -> None:
        """Refresh re-follow and going-dark signals."""
        if self.target_id is None:
            return

        signals_tab = self.sender() if hasattr(self, "sender") else None
        if signals_tab is None:
            # Find signals tab
            for i in range(self.findChild(QTabWidget).count()):
                w = self.findChild(QTabWidget).widget(i)
                if hasattr(w, "refollows_list"):
                    signals_tab = w
                    break

        if signals_tab is None:
            return

        # Re-follows
        refollows = detect_refollows(self.db_path, self.target_id)
        signals_tab.refollows_list.clear()
        for rf in refollows:
            label = f"@{rf['username']} — {rf['refollowed_at']}"
            signals_tab.refollows_list.addItem(QListWidgetItem(label))
        if not refollows:
            signals_tab.refollows_list.addItem(QListWidgetItem("(none detected)"))

        # Going-dark
        days = days_since_last_post(self.db_path, self.target_id)
        signals_tab.status_list.clear()
        if days is None:
            signals_tab.status_list.addItem(QListWidgetItem("No posts found"))
        elif days > 30:
            signals_tab.status_list.addItem(
                QListWidgetItem(f"🔴 SILENT {days} days — possible account takeover")
            )
        elif days > 14:
            signals_tab.status_list.addItem(
                QListWidgetItem(f"🟡 Quiet {days} days — reduced activity")
            )
        else:
            signals_tab.status_list.addItem(
                QListWidgetItem(f"🟢 Active — last post {days} days ago")
            )
