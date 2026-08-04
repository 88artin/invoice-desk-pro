from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtGui import QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from invoicedesk.config import APP_NAME, ASSET_DIR, DATABASE_PATH
from invoicedesk.database import Database
from invoicedesk.repositories import (
    CustomerRepository,
    ProductRepository,
    SettingsRepository,
)
from invoicedesk.services.backup_service import BackupService
from invoicedesk.services.csv_service import CsvService
from invoicedesk.services.invoice_service import InvoiceService
from invoicedesk.services.pdf_service import PdfService
from invoicedesk.ui.main_window import MainWindow


def configure_application(application: QApplication) -> None:
    """Apply bundled styling and make the standard Windows UI font available."""
    if not QFontDatabase.families():
        windows_root = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
        if windows_root:
            windows_directory = Path(windows_root)
            for filename in ("segoeui.ttf", "arial.ttf"):
                font_path = windows_directory / "Fonts" / filename
                if (
                    font_path.is_file()
                    and QFontDatabase.addApplicationFont(str(font_path)) >= 0
                ):
                    break
    icon_path = ASSET_DIR / "icon.ico"
    if icon_path.is_file():
        application.setWindowIcon(QIcon(str(icon_path)))
    stylesheet = ASSET_DIR / "styles.qss"
    if stylesheet.is_file():
        application.setStyleSheet(stylesheet.read_text(encoding="utf-8"))


def build_window(database_path=DATABASE_PATH) -> MainWindow:
    database = Database(database_path)
    database.initialize()
    customers = CustomerRepository(database)
    products = ProductRepository(database)
    settings = SettingsRepository(database)
    invoices = InvoiceService(database)
    pdf_service = PdfService(invoices, settings)
    csv_service = CsvService(customers, products, invoices)
    backup_service = BackupService(database)
    return MainWindow(
        database,
        customers,
        products,
        settings,
        invoices,
        pdf_service,
        csv_service,
        backup_service,
    )


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName(APP_NAME)
    application.setOrganizationName("InvoiceDesk")
    configure_application(application)
    try:
        window = build_window()
        window.show()
        return application.exec()
    except Exception as exc:
        QMessageBox.critical(None, APP_NAME, f"Unable to start the application:\n{exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
