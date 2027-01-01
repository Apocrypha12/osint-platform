"""Collapsible panel: header button toggles a body grid."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QGridLayout,
    QPushButton,
    QLabel,
)


class CollapsiblePanel(QWidget):
    """Header button toggles visibility of a key/value grid."""

    def __init__(self, title: str = "Shortcuts", parent=None):
        super().__init__(parent)
        self._title = title

        # Toggle button
        self._toggle = QPushButton(f"▸ {title}")
        self._toggle.setFlat(True)
        self._toggle.setCheckable(True)
        self._toggle.setCursor(Qt.PointingHandCursor)
        self._toggle.toggled.connect(self._on_toggle)

        # Body grid
        self._body = QWidget()
        self._body.setVisible(False)
        self._grid = QGridLayout(self._body)
        self._grid.setContentsMargins(12, 4, 4, 4)

        # Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._toggle)
        layout.addWidget(self._body)

    def _on_toggle(self, checked: bool) -> None:
        """Toggle body visibility and update arrow."""
        self._body.setVisible(checked)
        self._toggle.setText(("▾ " if checked else "▸ ") + self._title)

    def set_rows(self, rows: list[tuple[str, str]]) -> None:
        """Populate grid with key/action pairs."""
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for i, (key, action) in enumerate(rows):
            k = QLabel(key)
            k.setStyleSheet("font-family: monospace; color: #3b82f6;")
            self._grid.addWidget(k, i, 0)
            self._grid.addWidget(QLabel(action), i, 1)

    def set_open(self, open_: bool) -> None:
        """Open or close the panel."""
        self._toggle.setChecked(open_)
