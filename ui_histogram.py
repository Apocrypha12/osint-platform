"""Histogram widget: activity by day and event kind."""
from __future__ import annotations

from PySide6.QtCore import Qt, QRect, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

KIND_COLORS = {
    "post": "#3b82f6",
    "new_post": "#22c55e",
    "new_collab": "#a855f7",
    "comment": "#f59e0b",
    "follow": "#22c55e",
    "unfollow": "#ef4444",
    "story": "#06b6d4",
}


class HistogramWidget(QWidget):
    """Stacked bar chart: activity by day, colored by event kind."""

    dayClicked = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(90)
        self.setMouseTracking(True)
        self._days: list[tuple[str, dict[str, int]]] = []
        self._max = 1
        self._rects: list[tuple[QRect, str, dict[str, int]]] = []

    def set_rows(self, rows: list[dict]) -> None:
        """Populate histogram from query rows (day, kind, n)."""
        by_day: dict[str, dict[str, int]] = {}
        for r in rows:
            by_day.setdefault(r["day"], {})[r["kind"]] = r["n"]
        self._days = sorted(by_day.items())
        self._max = max((sum(v.values()) for _, v in self._days), default=1)
        self.update()

    def paintEvent(self, event) -> None:
        """Paint stacked bars."""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        self._rects.clear()

        if not self._days:
            p.drawText(self.rect(), Qt.AlignCenter, "No data in range")
            return

        n = len(self._days)
        bar_w = max(2, w // n)
        for i, (day, kinds) in enumerate(self._days):
            x = i * bar_w
            y = h
            for kind, count in kinds.items():
                bh = max(1, int((count / self._max) * (h - 6)))
                p.fillRect(
                    x,
                    y - bh,
                    bar_w - 1,
                    bh,
                    QColor(KIND_COLORS.get(kind, "#888888")),
                )
                y -= bh
            self._rects.append((QRect(x, 0, bar_w, h), day, kinds))
        p.end()

    def mouseMoveEvent(self, event) -> None:
        """Show tooltip on hover."""
        for rect, day, kinds in self._rects:
            if rect.contains(event.position().toPoint()):
                total = sum(kinds.values())
                parts = ", ".join(f"{k}: {v}" for k, v in kinds.items())
                self.setToolTip(f"{day} — {total} ({parts})")
                return
        self.setToolTip("")

    def mousePressEvent(self, event) -> None:
        """Emit dayClicked signal when bar is clicked."""
        pos = event.position().toPoint()
        for rect, day, kinds in self._rects:
            if rect.contains(pos):
                self.dayClicked.emit(day)
                return
