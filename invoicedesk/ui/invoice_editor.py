from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)

from ..services.invoice_service import STATUSES, calculate_invoice
from .common import configure_table, show_error


class InvoiceEditor(QDialog):
    def __init__(
        self,
        customer_repository,
        product_repository,
        settings_repository,
        parent=None,
        invoice: dict | None = None,
    ):
        super().__init__(parent)
        self.customers = customer_repository
        self.products = product_repository
        self.settings = settings_repository
        self.invoice = invoice
        self.setWindowTitle("Edit invoice" if invoice else "New invoice")
        self.resize(1040, 720)
        root = QVBoxLayout(self)

        header = QGridLayout()
        self.number = QLabel(invoice["invoice_number"] if invoice else "Assigned when saved")
        self.number.setObjectName("invoiceNumber")
        self.customer = QComboBox()
        self.customer.setMinimumWidth(280)
        for row in self.customers.list():
            label = row["full_name"]
            if row["company_name"]:
                label += f" — {row['company_name']}"
            self.customer.addItem(label, row["id"])
        self.issue_date = QDateEdit(QDate.currentDate())
        self.issue_date.setCalendarPopup(True)
        self.issue_date.setDisplayFormat("yyyy-MM-dd")
        self.has_due_date = QCheckBox("Due date")
        self.has_due_date.setChecked(True)
        self.due_date = QDateEdit(QDate.currentDate().addDays(14))
        self.due_date.setCalendarPopup(True)
        self.due_date.setDisplayFormat("yyyy-MM-dd")
        self.has_due_date.toggled.connect(self.due_date.setEnabled)
        self.status = QComboBox()
        self.status.addItems(STATUSES)
        header.addWidget(QLabel("Invoice number"), 0, 0)
        header.addWidget(self.number, 0, 1)
        header.addWidget(QLabel("Customer *"), 1, 0)
        header.addWidget(self.customer, 1, 1)
        header.addWidget(QLabel("Issue date"), 0, 2)
        header.addWidget(self.issue_date, 0, 3)
        header.addWidget(self.has_due_date, 1, 2)
        header.addWidget(self.due_date, 1, 3)
        header.addWidget(QLabel("Status"), 0, 4)
        header.addWidget(self.status, 0, 5)
        header.setColumnStretch(1, 1)
        root.addLayout(header)

        item_toolbar = QHBoxLayout()
        self.product_picker = QComboBox()
        self.product_picker.setMinimumWidth(300)
        self._reload_products()
        add_product = QPushButton("Add selected item")
        add_product.setObjectName("primaryButton")
        add_product.clicked.connect(self.add_selected_product)
        add_custom = QPushButton("Add custom line")
        add_custom.clicked.connect(self.add_custom_line)
        remove = QPushButton("Remove line")
        remove.setObjectName("dangerButton")
        remove.clicked.connect(self.remove_line)
        item_toolbar.addWidget(QLabel("Product / service"))
        item_toolbar.addWidget(self.product_picker, 1)
        item_toolbar.addWidget(add_product)
        item_toolbar.addWidget(add_custom)
        item_toolbar.addWidget(remove)
        root.addLayout(item_toolbar)

        self.items = QTableWidget(0, 5)
        self.items.setHorizontalHeaderLabels(
            ["Source", "Description", "Quantity", "Unit price", "Line total"]
        )
        configure_table(self.items)
        self.items.setEditTriggers(
            QTableWidget.EditTrigger.DoubleClicked
            | QTableWidget.EditTrigger.SelectedClicked
            | QTableWidget.EditTrigger.EditKeyPressed
        )
        self.items.horizontalHeader().setSectionResizeMode(
            1, self.items.horizontalHeader().ResizeMode.Stretch
        )
        self.items.cellChanged.connect(self.recalculate)
        root.addWidget(self.items, 1)

        bottom = QHBoxLayout()
        notes_form = QFormLayout()
        self.notes = QTextEdit()
        self.notes.setPlaceholderText("Optional payment instructions or notes")
        self.notes.setMaximumHeight(120)
        notes_form.addRow("Notes", self.notes)
        bottom.addLayout(notes_form, 1)

        totals_frame = QFrame()
        totals_frame.setObjectName("totalsPanel")
        totals_layout = QFormLayout(totals_frame)
        self.discount_type = QComboBox()
        self.discount_type.addItems(["None", "Fixed", "Percentage"])
        self.discount_value = QLineEdit("0")
        self.tax_rate = QLineEdit(self.settings.get("default_tax_rate", "0"))
        self.subtotal_label = QLabel("0.00")
        self.discount_label = QLabel("0.00")
        self.tax_label = QLabel("0.00")
        self.grand_total_label = QLabel("0.00")
        self.grand_total_label.setObjectName("grandTotal")
        totals_layout.addRow("Discount type", self.discount_type)
        totals_layout.addRow("Discount value", self.discount_value)
        totals_layout.addRow("Tax rate %", self.tax_rate)
        totals_layout.addRow("Subtotal", self.subtotal_label)
        totals_layout.addRow("Discount", self.discount_label)
        totals_layout.addRow("Tax", self.tax_label)
        totals_layout.addRow("Grand total", self.grand_total_label)
        bottom.addWidget(totals_frame)
        root.addLayout(bottom)
        self.discount_type.currentTextChanged.connect(self.recalculate)
        self.discount_value.textChanged.connect(self.recalculate)
        self.tax_rate.textChanged.connect(self.recalculate)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        if invoice:
            self._load(invoice)
        self.recalculate()

    def _reload_products(self) -> None:
        self.product_picker.clear()
        for product in self.products.list(active_only=True):
            label = f"{product['name']} ({product['unit']})"
            self.product_picker.addItem(label, product)

    def _load(self, invoice: dict) -> None:
        customer_index = self.customer.findData(invoice["customer_id"])
        if customer_index >= 0:
            self.customer.setCurrentIndex(customer_index)
        self.issue_date.setDate(QDate.fromString(invoice["issue_date"], "yyyy-MM-dd"))
        if invoice.get("due_date"):
            self.has_due_date.setChecked(True)
            self.due_date.setDate(QDate.fromString(invoice["due_date"], "yyyy-MM-dd"))
        else:
            self.has_due_date.setChecked(False)
        self.status.setCurrentText(invoice["status"])
        self.notes.setPlainText(invoice.get("notes") or "")
        self.discount_type.setCurrentText(invoice.get("discount_type") or "None")
        self.discount_value.setText(str(invoice.get("discount_value") or "0"))
        self.tax_rate.setText(str(invoice.get("tax_rate") or "0"))
        for item in invoice["items"]:
            self._add_row(
                item.get("product_id"),
                "Catalog item" if item.get("product_id") else "Custom",
                item["description"],
                item["quantity"],
                item["unit_price"],
            )

    def _add_row(
        self,
        product_id: int | None,
        source: str,
        description: str,
        quantity: str = "1",
        unit_price: str = "0",
    ) -> None:
        self.items.blockSignals(True)
        row = self.items.rowCount()
        self.items.insertRow(row)
        source_item = QTableWidgetItem(source)
        source_item.setData(Qt.ItemDataRole.UserRole, product_id)
        source_item.setFlags(source_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        total_item = QTableWidgetItem("0.00")
        total_item.setFlags(total_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.items.setItem(row, 0, source_item)
        self.items.setItem(row, 1, QTableWidgetItem(description))
        self.items.setItem(row, 2, QTableWidgetItem(str(quantity)))
        self.items.setItem(row, 3, QTableWidgetItem(str(unit_price)))
        self.items.setItem(row, 4, total_item)
        self.items.blockSignals(False)
        self.recalculate()

    def add_selected_product(self) -> None:
        product = self.product_picker.currentData()
        if not product:
            show_error(self, "Create an active product or service first.")
            return
        self._add_row(
            product["id"],
            product["name"],
            product["description"] or product["name"],
            "1",
            product["unit_price"],
        )

    def add_custom_line(self) -> None:
        self._add_row(None, "Custom", "", "1", "0")

    def remove_line(self) -> None:
        row = self.items.currentRow()
        if row >= 0:
            self.items.removeRow(row)
            self.recalculate()

    def _raw_items(self) -> list[dict]:
        values = []
        for row in range(self.items.rowCount()):
            values.append(
                {
                    "product_id": self.items.item(row, 0).data(Qt.ItemDataRole.UserRole),
                    "description": self.items.item(row, 1).text(),
                    "quantity": self.items.item(row, 2).text(),
                    "unit_price": self.items.item(row, 3).text(),
                }
            )
        return values

    def recalculate(self, *_args) -> None:
        discount_type = self.discount_type.currentText()
        try:
            totals = calculate_invoice(
                self._raw_items(),
                None if discount_type == "None" else discount_type,
                self.discount_value.text() or "0",
                self.tax_rate.text() or "0",
            )
            self.items.blockSignals(True)
            for row, item in enumerate(totals["items"]):
                self.items.item(row, 4).setText(f"{Decimal(item['line_total']):,.2f}")
            self.items.blockSignals(False)
            currency = self.settings.get("default_currency", "USD")
            self.subtotal_label.setText(f"{totals['subtotal']:,.2f} {currency}")
            self.discount_label.setText(f"{totals['discount_amount']:,.2f} {currency}")
            self.tax_label.setText(f"{totals['tax_amount']:,.2f} {currency}")
            self.grand_total_label.setText(f"{totals['grand_total']:,.2f} {currency}")
        except Exception:
            self.items.blockSignals(False)
            self.subtotal_label.setText("—")
            self.discount_label.setText("—")
            self.tax_label.setText("—")
            self.grand_total_label.setText("Check values")

    def values(self) -> dict:
        discount_type = self.discount_type.currentText()
        return {
            "customer_id": self.customer.currentData(),
            "issue_date": self.issue_date.date().toString("yyyy-MM-dd"),
            "due_date": (
                self.due_date.date().toString("yyyy-MM-dd")
                if self.has_due_date.isChecked()
                else None
            ),
            "status": self.status.currentText(),
            "discount_type": None if discount_type == "None" else discount_type,
            "discount_value": self.discount_value.text() or "0",
            "tax_rate": self.tax_rate.text() or "0",
            "notes": self.notes.toPlainText(),
            "items": self._raw_items(),
        }

    def _validate_and_accept(self) -> None:
        try:
            values = self.values()
            if not values["customer_id"]:
                raise ValueError("Select a customer.")
            calculate_invoice(
                values["items"],
                values["discount_type"],
                values["discount_value"],
                values["tax_rate"],
            )
            if values["due_date"] and values["due_date"] < values["issue_date"]:
                raise ValueError("Due date cannot be earlier than issue date.")
        except Exception as exc:
            show_error(self, exc)
            return
        self.accept()
