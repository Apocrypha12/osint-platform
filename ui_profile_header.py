"""Profile header: display info + timezone inference badge."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QPushButton,
)

from analysis.timezone import infer_timezone


class ProfileHeader(QWidget):
    """Header showing profile info, timezone badge, and action buttons."""

    def __init__(self, db_path, target: dict | None = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.target = target

        # Profile info
        self.name_label = QLabel()
        self.name_label.setStyleSheet("font-weight: bold; font-size: 14px;")

        self.handle_label = QLabel()
        self.handle_label.setStyleSheet("color: #666;")

        self.bio_label = QLabel()
        self.bio_label.setStyleSheet("font-size: 11px;")
        self.bio_label.setWordWrap(True)

        # Timezone badge
        self.tz_badge = QLabel()
        self.tz_badge.setStyleSheet(
            "background: #f0f0f0; padding: 4px 8px; border-radius: 4px; "
            "font-size: 11px; font-weight: bold; color: #3b82f6;"
        )
        self.tz_badge.setVisible(False)

        # Action buttons
        self.analyze_btn = QPushButton("Analyze Network")
        self.timeline_btn = QPushButton("View Timeline")

        # Layout
        left = QVBoxLayout()
        left.addWidget(self.name_label)
        left.addWidget(self.handle_label)
        left.addWidget(self.bio_label)
        left.addStretch()

        top = QHBoxLayout()
        top.addLayout(left)
        top.addWidget(self.tz_badge)
        top.addStretch()

        buttons = QHBoxLayout()
        buttons.addWidget(self.analyze_btn)
        buttons.addWidget(self.timeline_btn)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addLayout(buttons)

        if target:
            self.set_profile(target)

    def set_profile(self, target: dict) -> None:
        """Load profile and compute timezone."""
        self.target = target

        self.name_label.setText(target.get("display_name") or target.get("username"))
        self.handle_label.setText(f"@{target['username']} • {target['platform']}")
        self.bio_label.setText(target.get("bio") or "(no bio)")

        # Infer and display timezone
        tz = infer_timezone(self.db_path, target["id"])
        if tz is not None:
            tz_str = f"UTC{tz:+d}" if tz != 0 else "UTC±0"
            self.tz_badge.setText(f"🌍 {tz_str}")
            self.tz_badge.setVisible(True)
        else:
            self.tz_badge.setVisible(False)
