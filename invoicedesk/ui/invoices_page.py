from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QDate, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..services.invoice_service import STATUSES
from .common import configure_table, confirm, selected_id, show_error, show_success
from .invoice_editor import InvoiceEditor


class InvoicesPage(QWidget):
    data_changed = Signal()

    def __init__(
        self,
        invoice_service,
        customer_repository,
        product_repository,
        settings_repository,
        pdf_service,
        csv_service,
    ):
        super().__init__()
        self.invoice_service = invoice_service
        self.customers = customer_repository
        self.products = product_repository
        self.settings = settings_repository
        self.pdf_service = pdf_service
        self.csv_service = csv_service
        layout = QVBoxLayout(self)
        title = QLabel("Invoices")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search invoice number…")
        self.customer_filter = QComboBox()
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All statuses", *STATUSES])
        self.use_dates = QCheckBox("Date range")
        self.date_from = QDateEdit(QDate.currentDate().addMonths(-1))
        self.date_to = QDateEdit(QDate.currentDate())
        for editor in (self.date_from, self.date_to):
            editor.setCalendarPopup(True)
            editor.setDisplayFormat("yyyy-MM-dd")
            editor.setEnabled(False)
        self.use_dates.toggled.connect(self.date_from.setEnabled)
        self.use_dates.toggled.connect(self.date_to.setEnabled)
        self.search.textChanged.connect(self.refresh)
        self.customer_filter.currentIndexChanged.connect(self.refresh)
        self.status_filter.currentIndexChanged.connect(self.refresh)
        self.use_dates.toggled.connect(self.refresh)
        self.date_from.dateChanged.connect(self.refresh)
        self.date_to.dateChanged.connect(self.refresh)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.customer_filter)
        filters.addWidget(self.status_filter)
        filters.addWidget(self.use_dates)
        filters.addWidget(self.date_from)
        filters.addWidget(self.date_to)
        layout.addLayout(filters)

        actions = QHBoxLayout()
        action_specs = [
            ("New invoice", "primaryButton", self.new_invoice),
            ("Edit / View", "", self.edit_invoice),
            ("Change status", "", self.change_status),
            ("Delete", "dangerButton", self.delete_invoice),
            ("Generate PDF", "", self.generate_pdf),
            ("Export selected CSV", "", self.export_selected_csv),
            ("Export list CSV", "", self.export_list_csv),
        ]
        for text, object_name, handler in action_specs:
            button = QPushButton(text)
            if object_name:
                button.setObjectName(object_name)
            button.clicked.connect(handler)
            actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            [
                "Invoice",
                "Customer",
                "Issue date",
                "Due date",
                "Status",
                "Subtotal",
                "Tax",
                "Grand total",
            ]
        )
        configure_table(self.table)
        self.table.horizontalHeader().setSectionResizeMode(
            1, self.table.horizontalHeader().ResizeMode.Stretch
        )
        self.table.doubleClicked.connect(self.edit_invoice)
        layout.addWidget(self.table, 1)

    def _reload_customer_filter(self) -> None:
        current = self.customer_filter.currentData()
        self.customer_filter.blockSignals(True)
        self.customer_filter.clear()
        self.customer_filter.addItem("All customers", None)
        for customer in self.customers.list():
            self.customer_filter.addItem(customer["full_name"], customer["id"])
        index = self.customer_filter.findData(current)
        self.customer_filter.setCurrentIndex(max(index, 0))
        self.customer_filter.blockSignals(False)

    def refresh(self) -> None:
        self._reload_customer_filter()
        status = self.status_filter.currentText()
        rows = self.invoice_service.list(
            search=self.search.text(),
            customer_id=self.customer_filter.currentData(),
            status=None if status == "All statuses" else status,
            date_from=(
                self.date_from.date().toString("yyyy-MM-dd")
                if self.use_dates.isChecked()
                else None
            ),
            date_to=(
                self.date_to.date().toString("yyyy-MM-dd")
                if self.use_dates.isChecked()
                else None
            ),
        )
        currency = self.settings.get("default_currency", "USD")
        self.table.setRowCount(len(rows))
        for row_index, invoice in enumerate(rows):
            values = [
                invoice["invoice_number"],
                invoice["customer_name"],
                invoice["issue_date"],
                invoice["due_date"] or "",
                invoice["status"],
                f"{Decimal(invoice['subtotal']):,.2f} {currency}",
                f"{Decimal(invoice['tax_amount']):,.2f} {currency}",
                f"{Decimal(invoice['grand_total']):,.2f} {currency}",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, invoice["id"])
                self.table.setItem(row_index, column, item)

    def new_invoice(self) -> None:
        if not self.customers.list():
            show_error(self, "Create a customer before creating an invoice.")
            return
        editor = InvoiceEditor(self.customers, self.products, self.settings, self)
        if editor.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            invoice_id = self.invoice_service.create(editor.values())
            invoice = self.invoice_service.get(invoice_id)
            self.refresh()
            self.data_changed.emit()
            show_success(self, f"Invoice {invoice['invoice_number']} created.")
        except Exception as exc:
            show_error(self, exc)

    def edit_invoice(self) -> None:
        invoice_id = selected_id(self.table)
        if invoice_id is None:
            show_error(self, "Select an invoice first.")
            return
        invoice = self.invoice_service.get(invoice_id)
        editor = InvoiceEditor(
            self.customers, self.products, self.settings, self, invoice=invoice
        )
        if editor.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.invoice_service.update(invoice_id, editor.values())
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Invoice updated.")
        except Exception as exc:
            show_error(self, exc)

    def change_status(self) -> None:
        invoice_id = selected_id(self.table)
        if invoice_id is None:
            show_error(self, "Select an invoice first.")
            return
        invoice = self.invoice_service.get(invoice_id)
        selected, accepted = QInputDialog.getItem(
            self,
            "Change status",
            "Status",
            list(STATUSES),
            list(STATUSES).index(invoice["status"]),
            False,
        )
        if not accepted:
            return
        try:
            self.invoice_service.change_status(invoice_id, selected)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            show_error(self, exc)

    def delete_invoice(self) -> None:
        invoice_id = selected_id(self.table)
        if invoice_id is None:
            show_error(self, "Select an invoice first.")
            return
        invoice = self.invoice_service.get(invoice_id)
        paid = invoice["status"] == "Paid"
        message = (
            "This invoice is PAID. Deleting it permanently changes revenue records.\n"
            "Delete it anyway?"
            if paid
            else "Delete this Draft invoice? This cannot be undone."
        )
        if not confirm(self, message, title="Delete invoice"):
            return
        try:
            self.invoice_service.delete(invoice_id, confirm_paid=paid)
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Invoice deleted.")
        except Exception as exc:
            show_error(self, exc)

    def generate_pdf(self) -> None:
        invoice_id = selected_id(self.table)
        if invoice_id is None:
            show_error(self, "Select an invoice first.")
            return
        try:
            path = self.pdf_service.generate(invoice_id)
            if confirm(self, f"PDF created:\n{path}\n\nOpen it now?", title="PDF ready"):
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))
        except Exception as exc:
            show_error(self, exc)

    def export_selected_csv(self) -> None:
        invoice_id = selected_id(self.table)
        if invoice_id is None:
            show_error(self, "Select an invoice first.")
            return
        invoice = self.invoice_service.get(invoice_id)
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export invoice",
            f"{invoice['invoice_number']}.csv",
            "CSV files (*.csv)",
        )
        if not filename:
            return
        try:
            path = self.csv_service.export_invoice(invoice_id, Path(filename))
            show_success(self, f"Invoice exported to:\n{path}")
        except Exception as exc:
            show_error(self, exc)

    def export_list_csv(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export invoices", "invoices.csv", "CSV files (*.csv)"
        )
        if not filename:
            return
        try:
            path = self.csv_service.export_invoice_list(Path(filename))
            show_success(self, f"Invoice list exported to:\n{path}")
        except Exception as exc:
            show_error(self, exc)
