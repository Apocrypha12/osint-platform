# ui/targets.py — Complete targets management panel
import csv
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QLineEdit, QComboBox,
    QMessageBox, QHeaderView, QFileDialog, QLabel
)

from db import connect, utcnow_iso


class TargetsPanel(QWidget):
    def __init__(self, db_path: Path, parent=None):
        super().__init__(parent)
        self.db_path = db_path

        # Input row
        self.platform = QComboBox()
        self.platform.addItems([
            "instagram", "tiktok", "threads", "snapchat",
            "facebook", "reddit", "x"
        ])
        self.username = QLineEdit()
        self.username.setPlaceholderText("username")
        self.username.returnPressed.connect(self._add)

        self.add_btn = QPushButton("Add")
        self.add_btn.clicked.connect(self._add)

        self.import_btn = QPushButton("Import CSV")
        self.import_btn.clicked.connect(self._import_csv)

        self.remove_btn = QPushButton("Remove selected")
        self.remove_btn.clicked.connect(self._remove)

        # Status label
        self.status = QLabel("0 targets")

        # Table
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "Platform", "Username", "Active", "Last polled"
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch
        )
        self.table.setSelectionBehavior(QTableWidget.SelectRows)

        # Layout
        top = QHBoxLayout()
        top.addWidget(self.platform)
        top.addWidget(self.username)
        top.addWidget(self.add_btn)
        top.addWidget(self.import_btn)
        top.addStretch()
        top.addWidget(self.remove_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.status)
        layout.addWidget(self.table)

        self._load()

    def _load(self) -> None:
        """Load targets from database."""
        conn = connect(self.db_path)
        try:
            rows = conn.execute(
                """SELECT t.id, t.platform, t.username, t.active, s.last_polled_at
                   FROM targets t
                   LEFT JOIN target_schedule s ON s.target_id = t.id
                   ORDER BY t.platform, t.username"""
            ).fetchall()
        finally:
            conn.close()

        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(r["platform"]))
            self.table.setItem(row, 1, QTableWidgetItem(r["username"]))
            self.table.setItem(row, 2, QTableWidgetItem(
                "yes" if r["active"] else "no"
            ))
            self.table.setItem(row, 3, QTableWidgetItem(
                (r["last_polled_at"] or "never")[:16]
            ))
            self.table.item(row, 0).setData(Qt.UserRole, r["id"])

        self.status.setText(f"{len(rows)} targets")

    def _add(self) -> None:
        """Add a single target."""
        platform = self.platform.currentText()
        username = self.username.text().strip().lstrip("@")
        if not username:
            return

        conn = connect(self.db_path)
        try:
            conn.execute(
                """INSERT OR IGNORE INTO targets
                   (platform, user_id, username, added_at)
                   VALUES (?, ?, ?, ?)""",
                (platform, username, username, utcnow_iso()),
            )
            row = conn.execute(
                "SELECT id FROM targets WHERE platform=? AND username=?",
                (platform, username),
            ).fetchone()
            if row:
                conn.execute(
                    """INSERT OR IGNORE INTO target_schedule
                       (target_id, platform, username, next_due_at)
                       VALUES (?, ?, ?, ?)""",
                    (row["id"], platform, username, utcnow_iso()),
                )
            conn.commit()
        finally:
            conn.close()

        self.username.clear()
        self._load()

    def _import_csv(self) -> None:
        """Import targets from CSV file."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Import targets", "", "CSV (*.csv)"
        )
        if not path:
            return

        n = self.import_csv(path)
        QMessageBox.information(
            self, "Import", f"Imported {n} target(s)"
        )
        self._load()

    def import_csv(self, path: str) -> int:
        """Import from CSV with columns: platform,username"""
        n = 0
        conn = connect(self.db_path)
        try:
            with Path(path).open(newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    platform = (row.get("platform") or "").strip()
                    username = (row.get("username") or "").strip().lstrip("@")
                    if not platform or not username:
                        continue

                    conn.execute(
                        """INSERT OR IGNORE INTO targets
                           (platform, user_id, username, added_at)
                           VALUES (?, ?, ?, ?)""",
                        (platform, username, username, utcnow_iso()),
                    )
                    t = conn.execute(
                        "SELECT id FROM targets WHERE platform=? AND username=?",
                        (platform, username),
                    ).fetchone()
                    if t:
                        conn.execute(
                            """INSERT OR IGNORE INTO target_schedule
                               (target_id, platform, username, next_due_at)
                               VALUES (?, ?, ?, ?)""",
                            (t["id"], platform, username, utcnow_iso()),
                        )
                    n += 1
            conn.commit()
        finally:
            conn.close()
        return n

    def _remove(self) -> None:
        """Remove selected targets."""
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return

        ids = [self.table.item(r.row(), 0).data(Qt.UserRole) for r in rows]
        if QMessageBox.question(
            self, "Remove",
            f"Remove {len(ids)} target(s)?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return

        conn = connect(self.db_path)
        try:
            for tid in ids:
                conn.execute("DELETE FROM targets WHERE id=?", (tid,))
            conn.commit()
        finally:
            conn.close()

        self._load()
