from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .common import confirm, show_error, show_success


class BackupPage(QWidget):
    data_changed = Signal()

    def __init__(self, service, database):
        super().__init__()
        self.service = service
        self.database = database
        root = QVBoxLayout(self)
        title = QLabel("Backup & Restore")
        title.setObjectName("pageTitle")
        root.addWidget(title)
        subtitle = QLabel("Protect your offline business data with validated SQLite backups")
        subtitle.setObjectName("pageSubtitle")
        root.addWidget(subtitle)

        backup_panel = QFrame()
        backup_panel.setObjectName("panel")
        backup_layout = QVBoxLayout(backup_panel)
        backup_title = QLabel("Create a database backup")
        backup_title.setObjectName("sectionTitle")
        backup_layout.addWidget(backup_title)
        backup_layout.addWidget(
            QLabel(
                "Creates a timestamped, integrity-checked copy of the current database."
            )
        )
        backup_button = QPushButton("Backup Database")
        backup_button.setObjectName("primaryButton")
        backup_button.clicked.connect(self.create_backup)
        backup_layout.addWidget(backup_button, 0)
        root.addWidget(backup_panel)

        restore_panel = QFrame()
        restore_panel.setObjectName("panel")
        restore_layout = QVBoxLayout(restore_panel)
        restore_title = QLabel("Restore from a backup")
        restore_title.setObjectName("sectionTitle")
        restore_layout.addWidget(restore_title)
        restore_layout.addWidget(
            QLabel(
                "The selected file is validated first. A safety backup of the current "
                "database is created before replacement."
            )
        )
        restore_button = QPushButton("Restore Database")
        restore_button.setObjectName("dangerButton")
        restore_button.clicked.connect(self.restore_backup)
        restore_layout.addWidget(restore_button, 0)
        root.addWidget(restore_panel)

        path_panel = QFrame()
        path_panel.setObjectName("panel")
        path_layout = QVBoxLayout(path_panel)
        path_layout.addWidget(QLabel("Current database"))
        database_path = QLabel(str(self.database.path.resolve()))
        database_path.setTextInteractionFlags(
            database_path.textInteractionFlags()
            | Qt.TextInteractionFlag.TextSelectableByMouse
        )
        database_path.setWordWrap(True)
        path_layout.addWidget(database_path)
        root.addWidget(path_panel)
        root.addStretch()

    def refresh(self) -> None:
        pass

    def create_backup(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "Choose backup folder")
        if not directory:
            return
        try:
            path = self.service.backup(directory)
            show_success(self, f"Backup created and validated:\n{path}")
        except Exception as exc:
            show_error(self, exc)

    def restore_backup(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Choose database backup", "", "SQLite databases (*.db *.sqlite);;All files (*)"
        )
        if not filename:
            return
        if not confirm(
            self,
            "Restore the selected database?\n\n"
            "The current database will be backed up automatically before restore, "
            "then every page will refresh.",
            title="Confirm database restore",
        ):
            return
        try:
            safety = self.service.restore(filename)
            self.data_changed.emit()
            show_success(
                self,
                "Database restored successfully.\n\n"
                f"Safety backup of the previous database:\n{safety}",
            )
        except Exception as exc:
            show_error(self, exc)
