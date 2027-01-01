"""PySide6 timeline feed widget with date range filtering."""
from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, QDate
from PySide6.QtWidgets import QListWidget
from PySide6.QtGui import QDesktopServices, QColor, QKeySequence
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QPushButton,
    QComboBox,
    QDateEdit,
    QCheckBox,
    QShortcut,
)

from timeline import get_timeline, get_histogram
from ui_histogram import HistogramWidget
from ui_collapsible import CollapsiblePanel

KIND_STYLE = {
    "post": ("📷", "#3b82f6"),
    "new_post": ("🆕", "#22c55e"),
    "new_collab": ("🤝", "#a855f7"),
    "comment": ("💬", "#f59e0b"),
    "follow": ("➕", "#22c55e"),
    "unfollow": ("➖", "#ef4444"),
    "story": ("⏳", "#06b6d4"),
}

FILTERS = {
    "All": None,
    "Posts": {"post", "new_post", "new_collab"},
    "Comments": {"comment"},
    "Follows": {"follow"},
    "Unfollows": {"unfollow"},
    "Stories": {"story"},
}

COMMENT_MODES = {
    "All comments": "all",
    "By target": "target",
    "By others": "others",
}

PRESETS = ["All time", "Last 7 days", "Last 30 days", "Last 90 days", "Custom"]

PRESET_SHORTCUTS = {
    "Ctrl+1": "All time",
    "Ctrl+2": "Last 7 days",
    "Ctrl+3": "Last 30 days",
    "Ctrl+4": "Last 90 days",
}

COMMENT_MODE_SHORTCUTS = {
    "Ctrl+Alt+1": "All comments",
    "Ctrl+Alt+2": "By target",
    "Ctrl+Alt+3": "By others",
}


class TimelineFeed(QWidget):
    """Chronological feed: posts, comments, follows, events, stories."""

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.target_id: int | None = None

        # Focus appearance
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("timelineFeed")
        self.setStyleSheet("#timelineFeed { border: 1px solid transparent; }")

        # Filter by event kind
        self.filter = QComboBox()
        self.filter.addItems(list(FILTERS))

        # Comment mode (all, target's own, or others)
        self.comment_mode = QComboBox()
        self.comment_mode.addItems(list(COMMENT_MODES))
        self.comment_mode.setToolTip(
            "Which comments to show — all on the target's posts, "
            "only the target's own, or only other people's"
        )

        # Date range presets
        self.preset = QComboBox()
        self.preset.addItems(PRESETS)

        # Custom date pickers
        today = QDate.currentDate()
        self.since = QDateEdit(today.addDays(-30))
        self.until = QDateEdit(today)
        for w in (self.since, self.until):
            w.setCalendarPopup(True)
            w.setDisplayFormat("yyyy-MM-dd")
            w.setEnabled(False)

        self.refresh_btn = QPushButton("Refresh")
        self.clear_day_btn = QPushButton("Clear day")
        self.clear_day_btn.setVisible(False)
        self.clear_day_btn.setToolTip(
            "Restore the previous date range (Ctrl+Shift+D)"
        )

        # Histogram
        self.histogram = HistogramWidget()

        # Saved range for restore
        self._saved_range: tuple[str, QDate, QDate] | None = None

        # Keyboard shortcuts (scoped to this widget)
        self.clear_shortcut = QShortcut(QKeySequence("Ctrl+Shift+D"), self)
        self.clear_shortcut.setContext(Qt.WidgetShortcut)
        self.clear_shortcut.activated.connect(self._clear_day)

        self._preset_shortcuts = []
        for key, name in PRESET_SHORTCUTS.items():
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.WidgetShortcut)
            sc.activated.connect(lambda n=name: self.preset.setCurrentText(n))
            self._preset_shortcuts.append(sc)

        self._comment_shortcuts = []
        for key, name in COMMENT_MODE_SHORTCUTS.items():
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.WidgetShortcut)
            sc.activated.connect(
                lambda n=name: self.comment_mode.setCurrentText(n)
            )
            self._comment_shortcuts.append(sc)

        # F1 to toggle shortcuts panel
        self.cheat_shortcut = QShortcut(QKeySequence("F1"), self)
        self.cheat_shortcut.setContext(Qt.WidgetShortcut)
        self.cheat_shortcut.activated.connect(
            lambda: self.cheat.set_open(not self.cheat._toggle.isChecked())
        )

        # Timeline list (doesn't steal focus)
        self.list = QListWidget()
        self.list.setAlternatingRowColors(True)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.itemDoubleClicked.connect(self._open_link)

        # Shortcuts panel
        self.cheat = CollapsiblePanel("Shortcuts")
        self.cheat.set_rows(self._shortcut_rows())

        # Top controls
        top = QHBoxLayout()
        top.addWidget(QLabel("Filter:"))
        top.addWidget(self.filter)
        top.addSpacing(12)
        top.addWidget(QLabel("Comments:"))
        top.addWidget(self.comment_mode)
        top.addSpacing(12)
        top.addWidget(QLabel("Range:"))
        top.addWidget(self.preset)
        top.addWidget(self.since)
        top.addWidget(QLabel("→"))
        top.addWidget(self.until)
        top.addStretch()
        top.addWidget(self.clear_day_btn)
        top.addWidget(self.refresh_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.cheat)
        layout.addWidget(self.histogram)
        layout.addWidget(self.list)

        # Connect signals
        self.refresh_btn.clicked.connect(self.refresh)
        self.clear_day_btn.clicked.connect(self._clear_day)
        self.filter.currentTextChanged.connect(self.refresh)
        self.comment_mode.currentTextChanged.connect(self.refresh)
        self.preset.currentTextChanged.connect(self._on_preset)
        self.since.dateChanged.connect(self._on_date_changed)
        self.until.dateChanged.connect(self._on_date_changed)
        self.histogram.dayClicked.connect(self._jump_to_day)

    def set_target(self, target_id: int) -> None:
        """Load timeline for a target."""
        self.target_id = target_id
        self.refresh()

    def _on_preset(self, name: str) -> None:
        """Handle preset selection."""
        self._saved_range = None
        self.clear_day_btn.setVisible(False)

        custom = name == "Custom"
        self.since.setEnabled(custom)
        self.until.setEnabled(custom)

        if custom:
            return

        today = QDate.currentDate()
        days_map = {
            "All time": None,
            "Last 7 days": 7,
            "Last 30 days": 30,
            "Last 90 days": 90,
        }
        days = days_map.get(name)

        if days is None:
            self.since.setDate(QDate(1970, 1, 1))
            self.until.setDate(today)
        else:
            self.since.setDate(today.addDays(-days))
            self.until.setDate(today)

        self.refresh()

    def _on_date_changed(self) -> None:
        """Handle manual date picker changes."""
        self._saved_range = None
        self.clear_day_btn.setVisible(False)
        self.refresh()

    def _range(self) -> tuple[str | None, str | None]:
        """Get date range for current preset."""
        if self.preset.currentText() == "All time":
            return None, None

        since = f"{self.since.date().toString('yyyy-MM-dd')}T00:00:00"
        until = f"{self.until.date().addDays(1).toString('yyyy-MM-dd')}T00:00:00"
        return since, until

    def _jump_to_day(self, day: str) -> None:
        """Jump to a day clicked on the histogram."""
        # 1) Try to find and scroll to the day in the loaded list
        for i in range(self.list.count()):
            item = self.list.item(i)
            row = item.data(Qt.UserRole)
            if row and (row["ts"] or "").startswith(day):
                self.list.scrollToItem(item, QListWidget.PositionAtTop)
                self.list.setCurrentItem(item)
                return

        # 2) Day not loaded — narrow range to that single day
        d = QDate.fromString(day, "yyyy-MM-dd")
        if not d.isValid():
            return

        # Save current range before narrowing
        self._saved_range = (
            self.preset.currentText(),
            self.since.date(),
            self.until.date(),
        )

        for w in (self.preset, self.since, self.until):
            w.blockSignals(True)
        self.preset.setCurrentText("Custom")
        self.since.setDate(d)
        self.until.setDate(d)
        for w in (self.preset, self.since, self.until):
            w.blockSignals(False)

        self.since.setEnabled(True)
        self.until.setEnabled(True)
        self.clear_day_btn.setVisible(True)
        self.refresh()

    def _clear_day(self) -> None:
        """Restore the range from before day narrowing."""
        if self._saved_range is None:
            return

        preset_text, since, until = self._saved_range

        for w in (self.preset, self.since, self.until):
            w.blockSignals(True)
        self.preset.setCurrentText(preset_text)
        self.since.setDate(since)
        self.until.setDate(until)
        for w in (self.preset, self.since, self.until):
            w.blockSignals(False)

        custom = preset_text == "Custom"
        self.since.setEnabled(custom)
        self.until.setEnabled(custom)
        self.clear_day_btn.setVisible(False)
        self._saved_range = None
        self.refresh()

    def refresh(self) -> None:
        """Reload timeline with current filter and date range."""
        self.list.clear()
        if self.target_id is None:
            self.histogram.set_rows([])
            return

        since, until = self._range()
        mode = COMMENT_MODES[self.comment_mode.currentText()]
        wanted = FILTERS[self.filter.currentText()]

        # Load histogram
        self.histogram.set_rows(
            get_histogram(
                self.db_path,
                self.target_id,
                since=since,
                until=until,
                comment_mode=mode,
            )
        )

        # Load timeline
        for row in get_timeline(
            self.db_path,
            self.target_id,
            since=since,
            until=until,
            limit=300,
            comment_mode=mode,
        ):
            if wanted is not None and row["kind"] not in wanted:
                continue
            self._add_row(row)

    def _add_row(self, r: dict) -> None:
        """Add a timeline row to the list widget."""
        icon, color = KIND_STYLE.get(r["kind"], ("•", "#888888"))
        text = (r["text"] or "").replace("\n", " ")
        if len(text) > 110:
            text = text[:107] + "…"
        actor = f"@{r['actor']}" if r["actor"] else ""
        ts = (r["ts"] or "")[:16].replace("T", " ")
        label = f"{icon}  {ts}  {actor}  {text}".strip()

        item = QListWidgetItem(label)
        item.setForeground(QColor(color))
        item.setData(Qt.UserRole, r)
        if r["link"]:
            item.setToolTip(r["link"])
        self.list.addItem(item)

    def _open_link(self, item: QListWidgetItem) -> None:
        """Open link on double-click."""
        row = item.data(Qt.UserRole)
        if row and row.get("link"):
            QDesktopServices.openUrl(QUrl(row["link"]))

    def _shortcut_rows(self) -> list[tuple[str, str]]:
        """Build list of shortcut rows for the panel."""
        rows = [(k, v) for k, v in PRESET_SHORTCUTS.items()]
        rows += [(k, v) for k, v in COMMENT_MODE_SHORTCUTS.items()]
        rows.append(("Ctrl+Shift+D", "Clear day"))
        rows.append(("F1", "Toggle this panel"))
        return rows

    def focusInEvent(self, event) -> None:
        """Highlight border and open shortcuts panel when widget gains focus."""
        super().focusInEvent(event)
        self.setStyleSheet("#timelineFeed { border: 1px solid #3b82f6; }")
        self.cheat.set_open(True)

    def focusOutEvent(self, event) -> None:
        """Remove highlight and close shortcuts panel when widget loses focus."""
        super().focusOutEvent(event)
        self.setStyleSheet("#timelineFeed { border: 1px solid transparent; }")
        self.cheat.set_open(False)

    def keyPressEvent(self, event) -> None:
        """Handle arrow key navigation."""
        if event.key() in (Qt.Key_Up, Qt.Key_Down):
            self._move_selection(-1 if event.key() == Qt.Key_Up else 1)
            return
        super().keyPressEvent(event)

    def _move_selection(self, delta: int) -> None:
        """Move list selection up/down."""
        n = self.list.count()
        if n == 0:
            return
        cur = self.list.currentRow()
        nxt = 0 if cur < 0 else max(0, min(n - 1, cur + delta))
        self.list.setCurrentRow(nxt)
        self.list.scrollToItem(self.list.item(nxt))
