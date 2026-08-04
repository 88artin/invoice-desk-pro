from __future__ import annotations

import sqlite3

from invoicedesk.services.backup_service import BackupService
from invoicedesk.validators import ValidationError
from tests.helpers import DatabaseTestCase


class BackupRestoreTests(DatabaseTestCase):
    def test_backup_creates_timestamped_valid_database(self) -> None:
        self.create_customer()
        service = BackupService(self.database, self.root / "backups")
        path = service.backup()
        self.assertTrue(path.is_file())
        self.assertRegex(path.name, r"invoice_desk_backup_\d{4}-\d{2}-\d{2}_\d{6}_\d{6}\.db")

    def test_backup_and_restore(self) -> None:
        customer_id = self.create_customer()
        service = BackupService(self.database, self.root / "backups")
        backup = service.backup()
        self.customers.delete(customer_id)
        safety = service.restore(backup)
        self.assertTrue(safety.is_file())
        self.assertEqual(len(self.customers.list()), 1)

    def test_restore_rejects_invalid_database(self) -> None:
        invalid = self.root / "invalid.db"
        sqlite3.connect(invalid).close()
        service = BackupService(self.database, self.root / "backups")
        with self.assertRaises(ValidationError):
            service.restore(invalid)
