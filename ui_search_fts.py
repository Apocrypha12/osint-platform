"""Full-text search widget using FTS5."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QListWidget,
    QListWidgetItem,
)

from db import connect


class FTSSearchBar(QWidget):
    """Search captions, comments, and bios using FTS5."""

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search posts, comments, bios…")
        self.search_input.returnPressed.connect(self.search)

        self.search_btn = QPushButton("Search")
        self.search_btn.clicked.connect(self.search)

        self.results_list = QListWidget()

        layout = QHBoxLayout()
        layout.addWidget(self.search_input)
        layout.addWidget(self.search_btn)
        layout.addWidget(self.results_list)

        self.setLayout(layout)

    def search(self) -> None:
        """Execute FTS5 search."""
        query = self.search_input.text().strip()
        if not query:
            self.results_list.clear()
            return

        conn = connect(self.db_path)
        try:
            rows = conn.execute(
                """SELECT kind, ref,
                          snippet(search_fts, 2, '[', ']', '…', 12) AS hit,
                          rank
                   FROM search_fts
                   WHERE search_fts MATCH ?
                   ORDER BY rank
                   LIMIT 50""",
                (query,),
            ).fetchall()
        finally:
            conn.close()

        self.results_list.clear()
        for row in rows:
            kind = row["kind"]
            ref = row["ref"]
            hit = row["hit"]
            icon = {"post": "📷", "comment": "💬", "bio": "👤"}.get(kind, "•")
            label = f"{icon} [{kind}] {ref}\n  {hit}"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, {"kind": kind, "ref": ref})
            self.results_list.addItem(item)

        if not rows:
            self.results_list.addItem(QListWidgetItem("(no results)"))


def setup_fts_index(db_path) -> None:
    """Initialize FTS5 table and populate from existing data."""
    conn = connect(db_path)
    try:
        # Create FTS table
        conn.execute(
            """CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
                kind, ref, text, content=''
            )"""
        )

        # Populate from posts
        conn.execute(
            """INSERT INTO search_fts (kind, ref, text)
               SELECT 'post', post_id, caption FROM posts
               WHERE caption IS NOT NULL"""
        )

        # Populate from comments
        conn.execute(
            """INSERT INTO search_fts (kind, ref, text)
               SELECT 'comment', comment_id, text FROM comments
               WHERE text IS NOT NULL"""
        )

        # Populate from bios
        conn.execute(
            """INSERT INTO search_fts (kind, ref, text)
               SELECT 'bio', id, bio FROM targets
               WHERE bio IS NOT NULL"""
        )

        conn.commit()
    finally:
        conn.close()
