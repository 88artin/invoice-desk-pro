from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .common import configure_table, confirm, selected_id, show_error, show_success


class CustomerDialog(QDialog):
    def __init__(self, parent=None, customer: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle("Edit customer" if customer else "New customer")
        self.setMinimumWidth(520)
        customer = customer or {}
        form = QFormLayout()
        self.full_name = QLineEdit(customer.get("full_name", ""))
        self.company_name = QLineEdit(customer.get("company_name", ""))
        self.phone = QLineEdit(customer.get("phone", ""))
        self.email = QLineEdit(customer.get("email", ""))
        self.address = QTextEdit(customer.get("address", ""))
        self.address.setMaximumHeight(70)
        self.tax_id = QLineEdit(customer.get("tax_id", ""))
        self.notes = QTextEdit(customer.get("notes", ""))
        self.notes.setMaximumHeight(90)
        form.addRow("Full name *", self.full_name)
        form.addRow("Company name", self.company_name)
        form.addRow("Phone", self.phone)
        form.addRow("Email", self.email)
        form.addRow("Address", self.address)
        form.addRow("Tax ID", self.tax_id)
        form.addRow("Notes", self.notes)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "full_name": self.full_name.text(),
            "company_name": self.company_name.text(),
            "phone": self.phone.text(),
            "email": self.email.text(),
            "address": self.address.toPlainText(),
            "tax_id": self.tax_id.text(),
            "notes": self.notes.toPlainText(),
        }


class CustomersPage(QWidget):
    data_changed = Signal()

    def __init__(self, repository, csv_service):
        super().__init__()
        self.repository = repository
        self.csv_service = csv_service
        layout = QVBoxLayout(self)
        title = QLabel("Customers")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name, company, phone or email…")
        self.search.textChanged.connect(self.refresh)
        add_button = QPushButton("New customer")
        add_button.setObjectName("primaryButton")
        add_button.clicked.connect(self.add_customer)
        edit_button = QPushButton("Edit")
        edit_button.clicked.connect(self.edit_customer)
        delete_button = QPushButton("Delete")
        delete_button.setObjectName("dangerButton")
        delete_button.clicked.connect(self.delete_customer)
        export_button = QPushButton("Export CSV")
        export_button.clicked.connect(self.export_csv)
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(add_button)
        toolbar.addWidget(edit_button)
        toolbar.addWidget(delete_button)
        toolbar.addWidget(export_button)
        layout.addLayout(toolbar)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Name", "Company", "Phone", "Email", "Tax ID", "Invoices", "Created"]
        )
        configure_table(self.table)
        self.table.horizontalHeader().setSectionResizeMode(0, self.table.horizontalHeader().ResizeMode.Stretch)
        self.table.doubleClicked.connect(self.edit_customer)
        layout.addWidget(self.table, 1)

    def refresh(self) -> None:
        rows = self.repository.list(self.search.text())
        self.table.setRowCount(len(rows))
        for row_index, customer in enumerate(rows):
            values = [
                customer["full_name"],
                customer["company_name"],
                customer["phone"],
                customer["email"],
                customer["tax_id"],
                customer["invoice_count"],
                customer["created_at"],
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value or ""))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, customer["id"])
                self.table.setItem(row_index, column, item)

    def add_customer(self) -> None:
        dialog = CustomerDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.repository.create(dialog.values())
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Customer created.")
        except Exception as exc:
            show_error(self, exc)

    def edit_customer(self) -> None:
        customer_id = selected_id(self.table)
        if customer_id is None:
            show_error(self, "Select a customer first.")
            return
        customer = self.repository.get(customer_id)
        dialog = CustomerDialog(self, customer)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.repository.update(customer_id, dialog.values())
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Customer updated.")
        except Exception as exc:
            show_error(self, exc)

    def delete_customer(self) -> None:
        customer_id = selected_id(self.table)
        if customer_id is None:
            show_error(self, "Select a customer first.")
            return
        if not confirm(self, "Delete the selected customer? This cannot be undone."):
            return
        try:
            self.repository.delete(customer_id)
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Customer deleted.")
        except Exception as exc:
            show_error(self, exc)

    def export_csv(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export customers", "customers.csv", "CSV files (*.csv)"
        )
        if not filename:
            return
        try:
            path = self.csv_service.export_customers(Path(filename))
            show_success(self, f"Customers exported to:\n{path}")
        except Exception as exc:
            show_error(self, exc)
