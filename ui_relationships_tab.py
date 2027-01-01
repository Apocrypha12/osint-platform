"""Relationship analysis UI: who engages with whom."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QGroupBox,
)

from analysis.relationships import (
    co_commenters,
    commenter_overlap,
    engagement_profile,
    follower_commenters,
    outbound_comments,
    who_they_comment_on,
    mutual_engagement,
)
from analysis.network import list_targets


class RelationshipsTab(QWidget):
    """Analyze who engages with target: co-commenters, overlaps, engagement patterns."""

    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path

        # Target selection
        self.target = QComboBox()
        self.other = QComboBox()
        self.run_btn = QPushButton("Analyze")
        self.overlap_btn = QPushButton("Commenter overlap")

        # Result lists
        self.co_list = QListWidget()
        self.engage_list = QListWidget()
        self.follower_list = QListWidget()
        self.overlap_list = QListWidget()
        self.outbound_list = QListWidget()
        self.comment_on_list = QListWidget()
        self.mutual_list = QListWidget()

        # Top row
        top = QHBoxLayout()
        top.addWidget(QLabel("Target:"))
        top.addWidget(self.target)
        top.addWidget(self.run_btn)
        top.addWidget(QLabel("Compare with:"))
        top.addWidget(self.other)
        top.addWidget(self.overlap_btn)
        top.addStretch()

        # Results layout
        layout = QVBoxLayout(self)
        layout.addLayout(top)

        for title, widget in (
            ("👥 Co-commenters (2+ shared posts — likely connected)",
             self.co_list),
            ("📊 Engagement profile (frequency, lifespan)",
             self.engage_list),
            ("🔗 Follower ∩ Commenter (engaged followers vs drive-by)",
             self.follower_list),
            ("🔀 Commenter overlap (accounts commenting on both targets)",
             self.overlap_list),
            ("➡️ Outbound comments (posts target engaged with)",
             self.outbound_list),
            ("👤 Who they comment on most (outbound engagement rollup)",
             self.comment_on_list),
            ("🔄 Mutual engagement (STRONGEST: both directions)",
             self.mutual_list),
        ):
            group = QGroupBox(title)
            QVBoxLayout(group).addWidget(widget)
            layout.addWidget(group)

        # Signals
        self.run_btn.clicked.connect(self._run_analysis)
        self.overlap_btn.clicked.connect(self._run_overlap)
        self.reload_targets()

    def reload_targets(self) -> None:
        """Reload target dropdown lists."""
        for combo in (self.target, self.other):
            combo.clear()
            for target in list_targets(self.db_path):
                label = f"{target['platform']}:{target['username']}"
                combo.addItem(label, target["id"])

    def _run_analysis(self) -> None:
        """Analyze relationships for selected target."""
        tid = self.target.currentData()
        if tid is None:
            return

        # Co-commenters
        self.co_list.clear()
        for row in co_commenters(self.db_path, tid):
            label = (
                f"@{row['a_name'] or row['a_id']} ↔ @{row['b_name'] or row['b_id']}  "
                f"({row['shared_posts']} shared posts)"
            )
            self.co_list.addItem(QListWidgetItem(label))

        # Engagement profile
        self.engage_list.clear()
        for row in engagement_profile(self.db_path, tid):
            first = (row["first_seen"] or "")[:10]
            last = (row["last_seen"] or "")[:10]
            label = (
                f"@{row['author_username'] or row['author_id']}  "
                f"{row['comments']} comments on {row['posts_commented']} posts  "
                f"({first} → {last})"
            )
            self.engage_list.addItem(QListWidgetItem(label))

        # Follower-commenters
        self.follower_list.clear()
        for row in follower_commenters(self.db_path, tid):
            label = (
                f"@{row['author_username'] or row['author_id']}  "
                f"{row['comments']} comments"
            )
            self.follower_list.addItem(QListWidgetItem(label))

        # Outbound comments
        self.outbound_list.clear()
        for row in outbound_comments(self.db_path, tid):
            who = f"@{row['post_author_username']}" if row["post_author_username"] else f"post {row['post_id']}"
            first = (row["first_seen"] or "")[:10]
            last = (row["last_seen"] or "")[:10]
            label = (
                f"commented on {who}  — {row['comments']} comment(s)  "
                f"({first} → {last})"
            )
            self.outbound_list.addItem(QListWidgetItem(label))

        # Who they comment on most
        self.comment_on_list.clear()
        for row in who_they_comment_on(self.db_path, tid):
            first = (row["first_seen"] or "")[:10]
            last = (row["last_seen"] or "")[:10]
            label = (
                f"@{row['post_author_username']}  — {row['comments']} comments "
                f"across {row['posts']} post(s)  "
                f"({first} → {last})"
            )
            self.comment_on_list.addItem(QListWidgetItem(label))

        # Mutual engagement (strongest signal)
        self.mutual_list.clear()
        for row in mutual_engagement(self.db_path, tid):
            label = (
                f"@{row['author_username'] or row['author_id']}  — "
                f"{row['on_target']} on target, {row['by_target']} by target"
            )
            self.mutual_list.addItem(QListWidgetItem(label))

    def _run_overlap(self) -> None:
        """Find commenters on both targets."""
        a_id = self.target.currentData()
        b_id = self.other.currentData()

        self.overlap_list.clear()

        if a_id is None or b_id is None or a_id == b_id:
            return

        for row in commenter_overlap(self.db_path, a_id, b_id):
            username = row["author_username"] or row["author_id"]
            self.overlap_list.addItem(QListWidgetItem(f"@{username}"))
