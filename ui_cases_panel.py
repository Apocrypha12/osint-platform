"""Case management UI panel."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QLabel,
    QInputDialog,
    QMessageBox,
    QFileDialog,
)

from cases import (
    create_case,
    add_target_to_case,
    add_note,
    list_cases,
    get_case_notes,
    case_timeline,
)
from analysis.network import list_targets
from report import build_case_report


class CasesPanel(QWidget):
    """Investigation case management panel."""

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path

        # Case selector
        self.cases_combo = QComboBox()
        self.new_case_btn = QPushButton("New case")
        self.report_btn = QPushButton("Generate report")
        self.report_btn.setEnabled(False)

        # Target selector and add button
        self.target_combo = QComboBox()
        self.add_target_btn = QPushButton("Add target")

        # Note input
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("Add note to this case…")
        self.add_note_btn = QPushButton("Add")

        # Case info
        self.case_info = QLabel()

        # Results lists
        self.notes_list = QListWidget()
        self.timeline_list = QListWidget()

        # Layout
        case_row = QHBoxLayout()
        case_row.addWidget(QLabel("Case:"))
        case_row.addWidget(self.cases_combo)
        case_row.addWidget(self.new_case_btn)
        case_row.addWidget(self.report_btn)
        case_row.addStretch()

        target_row = QHBoxLayout()
        target_row.addWidget(QLabel("Add target:"))
        target_row.addWidget(self.target_combo)
        target_row.addWidget(self.add_target_btn)
        target_row.addStretch()

        note_row = QHBoxLayout()
        note_row.addWidget(self.note_input)
        note_row.addWidget(self.add_note_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(case_row)
        layout.addLayout(target_row)
        layout.addLayout(note_row)
        layout.addWidget(self.case_info)
        layout.addWidget(QLabel("Case notes:"))
        layout.addWidget(self.notes_list, 1)
        layout.addWidget(QLabel("Case timeline (all events):"))
        layout.addWidget(self.timeline_list, 1)

        # Signals
        self.new_case_btn.clicked.connect(self._new_case)
        self.add_target_btn.clicked.connect(self._add_target)
        self.add_note_btn.clicked.connect(self._add_note)
        self.report_btn.clicked.connect(self._generate_report)
        self.cases_combo.currentIndexChanged.connect(self._refresh)

        self._reload()

    def _reload(self) -> None:
        """Reload case and target lists."""
        self.cases_combo.clear()
        for case in list_cases(self.db_path):
            label = f"{case['name']} ({case['targets']} targets)"
            self.cases_combo.addItem(label, case["id"])

        self.target_combo.clear()
        for target in list_targets(self.db_path):
            label = f"{target['platform']}:{target['username']}"
            self.target_combo.addItem(label, target["id"])

        self._refresh()

    def _new_case(self) -> None:
        """Create a new case."""
        name, ok = QInputDialog.getText(self, "New case", "Case name:")
        if ok and name.strip():
            create_case(self.db_path, name.strip())
            self._reload()

    def _add_target(self) -> None:
        """Add selected target to current case."""
        case_id = self.cases_combo.currentData()
        target_id = self.target_combo.currentData()

        if case_id is None or target_id is None:
            QMessageBox.warning(self, "Error", "Select a case and target")
            return

        add_target_to_case(self.db_path, case_id, target_id)
        self._refresh()

    def _add_note(self) -> None:
        """Add note to current case."""
        case_id = self.cases_combo.currentData()
        text = self.note_input.text().strip()

        if case_id is None or not text:
            return

        add_note(self.db_path, case_id, text, self.target_combo.currentData())
        self.note_input.clear()
        self._refresh()

    def _refresh(self) -> None:
        """Refresh case info and timeline."""
        case_id = self.cases_combo.currentData()
        self.report_btn.setEnabled(case_id is not None)

        if case_id is None:
            self.case_info.setText("")
            self.notes_list.clear()
            self.timeline_list.clear()
            return

        # Case info
        cases = list_cases(self.db_path)
        case = next((c for c in cases if c["id"] == case_id), None)
        if case:
            info = f"{case['targets']} targets • Created {case['created_at'][:10]}"
            if case.get("description"):
                info += f" • {case['description']}"
            self.case_info.setText(info)

        # Notes
        self.notes_list.clear()
        for note in get_case_notes(self.db_path, case_id):
            prefix = f"@{note['username']}: " if note["username"] else ""
            item = QListWidgetItem(f"{prefix}{note['text']}")
            item.setToolTip(note["created_at"])
            self.notes_list.addItem(item)

        # Timeline
        self.timeline_list.clear()
        for event in case_timeline(self.db_path, case_id):
            label = (
                f"{event['platform']}:{event['username']} "
                f"{event['kind']} "
                f"{(event['ts'] or '')[:16]}"
            )
            if event.get("actor"):
                label += f" @{event['actor']}"
            self.timeline_list.addItem(QListWidgetItem(label))

    def _generate_report(self) -> None:
        """Generate and export standalone HTML case report."""
        case_id = self.cases_combo.currentData()
        if case_id is None:
            return

        # File save dialog
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save case report",
            f"case_{case_id}.html",
            "HTML (*.html)",
        )
        if not path:
            return

        # Generate report
        try:
            out_path = build_case_report(self.db_path, case_id, Path(path))
        except Exception as e:
            QMessageBox.warning(self, "Report failed", str(e))
            return

        # Success
        QMessageBox.information(self, "Report saved", f"Saved to:\n{out_path}")

        # Open in browser
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(out_path)))
