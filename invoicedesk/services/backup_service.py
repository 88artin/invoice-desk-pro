from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from ..config import BACKUP_DIR
from ..database import Database
from ..validators import ValidationError


class BackupService:
    def __init__(self, database: Database, backup_dir: str | Path = BACKUP_DIR):
        self.database = database
        self.backup_dir = Path(backup_dir)

    def backup(self, destination_dir: str | Path | None = None) -> Path:
        destination = Path(destination_dir or self.backup_dir)
        destination.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
        path = destination / f"invoice_desk_backup_{timestamp}.db"
        with self.database.connect() as source:
            target = sqlite3.connect(path)
            try:
                source.backup(target)
            finally:
                target.close()
        valid, message = Database.validate_file(path)
        if not valid:
            path.unlink(missing_ok=True)
            raise ValidationError(f"Backup validation failed: {message}")
        return path

    def restore(self, source_path: str | Path) -> Path:
        source = Path(source_path)
        valid, message = Database.validate_file(source)
        if not valid:
            raise ValidationError(message)
        safety_backup = self.backup()
        temporary = self.database.path.with_suffix(".restore.tmp")
        try:
            shutil.copy2(source, temporary)
            copied_valid, copied_message = Database.validate_file(temporary)
            if not copied_valid:
                raise ValidationError(copied_message)
            temporary.replace(self.database.path)
            self.database.initialize()
        finally:
            temporary.unlink(missing_ok=True)
        return safety_backup
