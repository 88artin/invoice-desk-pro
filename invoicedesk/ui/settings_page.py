from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..validators import percentage, required_text
from .common import show_error, show_success


class SettingsPage(QWidget):
    data_changed = Signal()

    def __init__(self, repository):
        super().__init__()
        self.repository = repository
        root = QVBoxLayout(self)
        title = QLabel("Company Settings")
        title.setObjectName("pageTitle")
        root.addWidget(title)
        subtitle = QLabel("Branding and defaults used on new invoices and PDF exports")
        subtitle.setObjectName("pageSubtitle")
        root.addWidget(subtitle)

        form = QFormLayout()
        form.setHorizontalSpacing(24)
        form.setVerticalSpacing(12)
        self.company_name = QLineEdit()
        self.company_phone = QLineEdit()
        self.company_email = QLineEdit()
        self.company_address = QTextEdit()
        self.company_address.setMaximumHeight(80)
        self.tax_id = QLineEdit()
        self.currency = QComboBox()
        self.currency.addItems(["USD", "EUR", "GBP", "IRR", "Toman"])
        self.tax_rate = QLineEdit()
        self.prefix = QLineEdit()
        self.logo_path = QLineEdit()
        self.pdf_directory = QLineEdit()

        logo_row = QWidget()
        logo_layout = QHBoxLayout(logo_row)
        logo_layout.setContentsMargins(0, 0, 0, 0)
        logo_layout.addWidget(self.logo_path, 1)
        logo_button = QPushButton("Browse…")
        logo_button.clicked.connect(self.choose_logo)
        logo_layout.addWidget(logo_button)

        pdf_row = QWidget()
        pdf_layout = QHBoxLayout(pdf_row)
        pdf_layout.setContentsMargins(0, 0, 0, 0)
        pdf_layout.addWidget(self.pdf_directory, 1)
        pdf_button = QPushButton("Browse…")
        pdf_button.clicked.connect(self.choose_pdf_directory)
        pdf_layout.addWidget(pdf_button)

        form.addRow("Company name *", self.company_name)
        form.addRow("Phone", self.company_phone)
        form.addRow("Email", self.company_email)
        form.addRow("Address", self.company_address)
        form.addRow("Tax ID", self.tax_id)
        form.addRow("Default currency", self.currency)
        form.addRow("Default tax rate %", self.tax_rate)
        form.addRow("Invoice prefix *", self.prefix)
        form.addRow("Company logo", logo_row)
        form.addRow("PDF output folder", pdf_row)
        root.addLayout(form)
        save = QPushButton("Save settings")
        save.setObjectName("primaryButton")
        save.clicked.connect(self.save)
        root.addWidget(save, 0)
        root.addStretch()
        self.refresh()

    def choose_logo(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Choose company logo", "", "Images (*.png *.jpg *.jpeg)"
        )
        if filename:
            self.logo_path.setText(filename)

    def choose_pdf_directory(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "Choose PDF output folder")
        if directory:
            self.pdf_directory.setText(directory)

    def refresh(self) -> None:
        settings = self.repository.all()
        self.company_name.setText(settings.get("company_name", ""))
        self.company_phone.setText(settings.get("company_phone", ""))
        self.company_email.setText(settings.get("company_email", ""))
        self.company_address.setPlainText(settings.get("company_address", ""))
        self.tax_id.setText(settings.get("tax_id", ""))
        self.currency.setCurrentText(settings.get("default_currency", "USD"))
        self.tax_rate.setText(settings.get("default_tax_rate", "0"))
        self.prefix.setText(settings.get("invoice_prefix", "INV"))
        self.logo_path.setText(settings.get("logo_path", ""))
        self.pdf_directory.setText(settings.get("pdf_output_directory", ""))

    def save(self) -> None:
        try:
            company_name = required_text(self.company_name.text(), "Company name")
            tax_rate = percentage(self.tax_rate.text(), "Default tax rate")
            prefix = required_text(self.prefix.text(), "Invoice prefix")
            if not all(character.isalnum() or character in "_-" for character in prefix):
                raise ValueError("Invoice prefix may contain letters, numbers, _ and - only.")
            self.repository.set_many(
                {
                    "company_name": company_name,
                    "company_phone": self.company_phone.text().strip(),
                    "company_email": self.company_email.text().strip(),
                    "company_address": self.company_address.toPlainText().strip(),
                    "tax_id": self.tax_id.text().strip(),
                    "default_currency": self.currency.currentText(),
                    "default_tax_rate": str(tax_rate),
                    "invoice_prefix": prefix.upper(),
                    "logo_path": self.logo_path.text().strip(),
                    "pdf_output_directory": self.pdf_directory.text().strip(),
                }
            )
            self.data_changed.emit()
            show_success(self, "Settings saved.")
        except Exception as exc:
            show_error(self, exc)
