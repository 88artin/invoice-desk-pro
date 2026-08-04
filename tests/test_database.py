from __future__ import annotations

import sqlite3

from invoicedesk.database import DEFAULT_SETTINGS, REQUIRED_TABLES, Database
from tests.helpers import DatabaseTestCase


class DatabaseTests(DatabaseTestCase):
    def test_database_initialization_creates_all_tables(self) -> None:
        with self.database.connect() as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        self.assertTrue(REQUIRED_TABLES.issubset(tables))

    def test_initialization_inserts_default_settings(self) -> None:
        self.assertEqual(self.settings.get("invoice_prefix"), "INV")
        self.assertEqual(self.settings.get("default_currency"), "USD")
        self.assertTrue(set(DEFAULT_SETTINGS).issubset(self.settings.all()))

    def test_foreign_keys_are_enabled_for_each_connection(self) -> None:
        with self.database.connect() as connection:
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_validate_database_rejects_unrelated_sqlite_file(self) -> None:
        unrelated = self.root / "unrelated.db"
        sqlite3.connect(unrelated).close()
        valid, message = Database.validate_file(unrelated)
        self.assertFalse(valid)
        self.assertIn("missing", message.lower())
