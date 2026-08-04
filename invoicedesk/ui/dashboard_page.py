from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .common import configure_table


class StatCard(QFrame):
    def __init__(self, title: str, accent: str):
        super().__init__()
        self.setObjectName("statCard")
        self.setStyleSheet(f"QFrame#statCard {{ border-top: 3px solid {accent}; }}")
        layout = QVBoxLayout(self)
        self.value = QLabel("0")
        self.value.setObjectName("statValue")
        label = QLabel(title)
        label.setObjectName("statLabel")
        layout.addWidget(self.value)
        layout.addWidget(label)


class DashboardPage(QWidget):
    def __init__(self, invoice_service, settings_repository):
        super().__init__()
        self.invoice_service = invoice_service
        self.settings_repository = settings_repository
        root = QVBoxLayout(self)
        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")
        subtitle = QLabel("A live overview of your business")
        subtitle.setObjectName("pageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        card_layout = QGridLayout()
        self.cards = {
            "customers": StatCard("Total customers", "#1769E0"),
            "products": StatCard("Active products & services", "#6B55D9"),
            "invoices": StatCard("Total invoices", "#008C7A"),
            "revenue": StatCard("Paid revenue", "#199B55"),
            "unpaid": StatCard("Unpaid invoices", "#EA8A18"),
        }
        for index, card in enumerate(self.cards.values()):
            card_layout.addWidget(card, index // 3, index % 3)
        root.addLayout(card_layout)

        status_frame = QFrame()
        status_frame.setObjectName("panel")
        status_layout = QHBoxLayout(status_frame)
        status_layout.addWidget(QLabel("Invoice status"))
        self.status_labels: dict[str, QLabel] = {}
        for status in ("Draft", "Unpaid", "Paid", "Cancelled"):
            label = QLabel(f"{status}: 0")
            label.setObjectName(f"status{status}")
            status_layout.addWidget(label)
            self.status_labels[status] = label
        status_layout.addStretch()
        root.addWidget(status_frame)

        recent_title = QLabel("Five most recent invoices")
        recent_title.setObjectName("sectionTitle")
        root.addWidget(recent_title)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Invoice", "Customer", "Issue date", "Status", "Grand total"]
        )
        configure_table(self.table)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(1, self.table.horizontalHeader().ResizeMode.Stretch)
        root.addWidget(self.table, 1)

    def refresh(self) -> None:
        stats = self.invoice_service.dashboard()
        currency = self.settings_repository.get("default_currency", "USD")
        for key in ("customers", "products", "invoices", "unpaid"):
            self.cards[key].value.setText(str(stats[key]))
        self.cards["revenue"].value.setText(f"{DecimalDisplay(stats['revenue'])} {currency}")
        for status, label in self.status_labels.items():
            label.setText(f"{status}: {stats['statuses'].get(status, 0)}")
        self.table.setRowCount(len(stats["recent"]))
        for row_index, invoice in enumerate(stats["recent"]):
            values = [
                invoice["invoice_number"],
                invoice["customer_name"],
                invoice["issue_date"],
                invoice["status"],
                f"{DecimalDisplay(invoice['grand_total'])} {currency}",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column in (0, 3, 4):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_index, column, item)


def DecimalDisplay(value: object) -> str:
    from decimal import Decimal

    return f"{Decimal(str(value or 0)):,.2f}"
