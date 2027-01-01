"""Network analysis UI: shared followers panel."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLabel,
)

from analysis.network import shared_followers, top_interactors, list_targets


class SharedFollowersPanel(QWidget):
    """Find accounts that follow both targets (identity linking)."""

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path

        # Target selectors
        self.target_a = QComboBox()
        self.target_b = QComboBox()
        self.run_btn = QPushButton("Find shared followers")

        # Results list
        self.list = QListWidget()

        # Layout
        top = QHBoxLayout()
        top.addWidget(QLabel("Target A:"))
        top.addWidget(self.target_a)
        top.addWidget(QLabel("Target B:"))
        top.addWidget(self.target_b)
        top.addWidget(self.run_btn)
        top.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.list)

        # Signals
        self.run_btn.clicked.connect(self._find_shared)
        self.reload_targets()

    def reload_targets(self) -> None:
        """Reload target dropdown list."""
        for combo in (self.target_a, self.target_b):
            combo.clear()
            for t in list_targets(self.db_path):
                label = f"{t['platform']}:{t['username']}"
                combo.addItem(label, t["id"])

    def _find_shared(self) -> None:
        """Find and display shared followers."""
        self.list.clear()

        a_id = self.target_a.currentData()
        b_id = self.target_b.currentData()

        if a_id is None or b_id is None or a_id == b_id:
            return

        followers = shared_followers(self.db_path, a_id, b_id)
        for follower in followers:
            username = follower.get("username") or follower.get("user_id")
            user_id = follower.get("user_id")
            label = f"@{username}  ({user_id})" if user_id != username else f"@{username}"
            self.list.addItem(QListWidgetItem(label))

        if not followers:
            self.list.addItem(QListWidgetItem("(no shared followers)"))


class TopInteractorsPanel(QWidget):
    """Most active commenters on target's posts."""

    def __init__(self, db_path, target_id: int | None = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.target_id = target_id

        # Target selector (optional if target_id set on init)
        self.target = QComboBox()
        self.run_btn = QPushButton("Show top commenters")

        # Results list
        self.list = QListWidget()

        # Layout
        top = QHBoxLayout()
        top.addWidget(QLabel("Target:"))
        top.addWidget(self.target)
        top.addWidget(self.run_btn)
        top.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.list)

        # Signals
        self.run_btn.clicked.connect(self._show_interactors)
        self.reload_targets()

        # If target_id provided, pre-select and auto-load
        if target_id is not None:
            self._show_interactors()

    def reload_targets(self) -> None:
        """Reload target dropdown list."""
        self.target.clear()
        for t in list_targets(self.db_path):
            label = f"{t['platform']}:{t['username']}"
            self.target.addItem(label, t["id"])

    def _show_interactors(self) -> None:
        """Display top interactors for selected target."""
        self.list.clear()

        target_id = self.target_id or self.target.currentData()
        if target_id is None:
            return

        interactors = top_interactors(self.db_path, target_id)
        for actor in interactors:
            username = actor.get("author_username") or actor.get("author_id")
            interactions = actor.get("interactions", 0)
            engagement = actor.get("engagement_count", 0)
            label = (
                f"@{username}: {interactions} comments ({engagement} engaged)"
                if engagement > 0
                else f"@{username}: {interactions} comments"
            )
            self.list.addItem(QListWidgetItem(label))

        if not interactors:
            self.list.addItem(QListWidgetItem("(no recent commenters)"))
