from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .common import configure_table, confirm, selected_id, show_error, show_success


class ProductDialog(QDialog):
    UNITS = ("pcs", "hour", "day", "kg", "meter", "service")

    def __init__(self, parent=None, product: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle("Edit product or service" if product else "New product or service")
        self.setMinimumWidth(500)
        product = product or {}
        form = QFormLayout()
        self.name = QLineEdit(product.get("name", ""))
        self.sku = QLineEdit(product.get("sku", "") or "")
        self.item_type = QComboBox()
        self.item_type.addItems(["Product", "Service"])
        self.item_type.setCurrentText(product.get("item_type", "Product"))
        self.unit = QComboBox()
        self.unit.setEditable(True)
        self.unit.addItems(self.UNITS)
        self.unit.setCurrentText(product.get("unit", "pcs"))
        self.price = QLineEdit(str(product.get("unit_price", "0")))
        self.description = QTextEdit(product.get("description", ""))
        self.description.setMaximumHeight(90)
        self.active = QCheckBox("Available for new invoices")
        self.active.setChecked(bool(product.get("active", True)))
        form.addRow("Name *", self.name)
        form.addRow("SKU", self.sku)
        form.addRow("Type", self.item_type)
        form.addRow("Unit", self.unit)
        form.addRow("Unit price *", self.price)
        form.addRow("Description", self.description)
        form.addRow("", self.active)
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
            "name": self.name.text(),
            "sku": self.sku.text(),
            "item_type": self.item_type.currentText(),
            "unit": self.unit.currentText(),
            "unit_price": self.price.text(),
            "description": self.description.toPlainText(),
            "active": self.active.isChecked(),
        }


class ProductsPage(QWidget):
    data_changed = Signal()

    def __init__(self, repository, csv_service, settings_repository):
        super().__init__()
        self.repository = repository
        self.csv_service = csv_service
        self.settings_repository = settings_repository
        layout = QVBoxLayout(self)
        title = QLabel("Products & Services")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name, SKU or description…")
        self.search.textChanged.connect(self.refresh)
        add_button = QPushButton("New item")
        add_button.setObjectName("primaryButton")
        add_button.clicked.connect(self.add_product)
        edit_button = QPushButton("Edit")
        edit_button.clicked.connect(self.edit_product)
        toggle_button = QPushButton("Activate / Deactivate")
        toggle_button.clicked.connect(self.toggle_product)
        delete_button = QPushButton("Delete")
        delete_button.setObjectName("dangerButton")
        delete_button.clicked.connect(self.delete_product)
        export_button = QPushButton("Export CSV")
        export_button.clicked.connect(self.export_csv)
        toolbar.addWidget(self.search, 1)
        for button in (add_button, edit_button, toggle_button, delete_button, export_button):
            toolbar.addWidget(button)
        layout.addLayout(toolbar)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Name", "SKU", "Type", "Unit", "Unit price", "Active", "Created"]
        )
        configure_table(self.table)
        self.table.horizontalHeader().setSectionResizeMode(0, self.table.horizontalHeader().ResizeMode.Stretch)
        self.table.doubleClicked.connect(self.edit_product)
        layout.addWidget(self.table, 1)

    def refresh(self) -> None:
        currency = self.settings_repository.get("default_currency", "USD")
        rows = self.repository.list(self.search.text())
        self.table.setRowCount(len(rows))
        for row_index, product in enumerate(rows):
            values = [
                product["name"],
                product["sku"] or "",
                product["item_type"],
                product["unit"],
                f"{Decimal(product['unit_price']):,.2f} {currency}",
                "Yes" if product["active"] else "No",
                product["created_at"],
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, product["id"])
                self.table.setItem(row_index, column, item)

    def add_product(self) -> None:
        dialog = ProductDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.repository.create(dialog.values())
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Product or service created.")
        except Exception as exc:
            show_error(self, exc)

    def edit_product(self) -> None:
        product_id = selected_id(self.table)
        if product_id is None:
            show_error(self, "Select a product or service first.")
            return
        dialog = ProductDialog(self, self.repository.get(product_id))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.repository.update(product_id, dialog.values())
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Product or service updated.")
        except Exception as exc:
            show_error(self, exc)

    def toggle_product(self) -> None:
        product_id = selected_id(self.table)
        if product_id is None:
            show_error(self, "Select a product or service first.")
            return
        product = self.repository.get(product_id)
        try:
            self.repository.set_active(product_id, not bool(product["active"]))
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            show_error(self, exc)

    def delete_product(self) -> None:
        product_id = selected_id(self.table)
        if product_id is None:
            show_error(self, "Select a product or service first.")
            return
        if not confirm(
            self,
            "Delete this product or service?\nHistorical invoice descriptions and prices will be preserved.",
        ):
            return
        try:
            self.repository.delete(product_id)
            self.refresh()
            self.data_changed.emit()
            show_success(self, "Product or service deleted.")
        except Exception as exc:
            show_error(self, exc)

    def export_csv(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export products", "products.csv", "CSV files (*.csv)"
        )
        if not filename:
            return
        try:
            path = self.csv_service.export_products(Path(filename))
            show_success(self, f"Products exported to:\n{path}")
        except Exception as exc:
            show_error(self, exc)
