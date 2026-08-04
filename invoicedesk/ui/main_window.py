from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..config import APP_NAME, APP_VERSION
from .backup_page import BackupPage
from .customers_page import CustomersPage
from .dashboard_page import DashboardPage
from .invoices_page import InvoicesPage
from .products_page import ProductsPage
from .settings_page import SettingsPage


class MainWindow(QMainWindow):
    PAGE_NAMES = (
        "Dashboard",
        "Customers",
        "Products & Services",
        "Invoices",
        "Settings",
        "Backup & Restore",
    )

    def __init__(
        self,
        database,
        customer_repository,
        product_repository,
        settings_repository,
        invoice_service,
        pdf_service,
        csv_service,
        backup_service,
    ):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.setMinimumSize(1200, 760)
        self.resize(1380, 860)
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 24, 18, 20)
        brand = QLabel("InvoiceDesk")
        brand.setObjectName("brand")
        pro = QLabel("PRO  •  v1.0.0")
        pro.setObjectName("brandSub")
        sidebar_layout.addWidget(brand)
        sidebar_layout.addWidget(pro)
        sidebar_layout.addSpacing(24)
        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        self.navigation.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for name in self.PAGE_NAMES:
            QListWidgetItem(name, self.navigation)
        sidebar_layout.addWidget(self.navigation, 1)
        offline = QLabel("● Offline & private")
        offline.setObjectName("offline")
        sidebar_layout.addWidget(offline)

        self.stack = QStackedWidget()
        self.dashboard = DashboardPage(invoice_service, settings_repository)
        self.customers = CustomersPage(customer_repository, csv_service)
        self.products = ProductsPage(
            product_repository, csv_service, settings_repository
        )
        self.invoices = InvoicesPage(
            invoice_service,
            customer_repository,
            product_repository,
            settings_repository,
            pdf_service,
            csv_service,
        )
        self.settings = SettingsPage(settings_repository)
        self.backup = BackupPage(backup_service, database)
        self.pages = [
            self.dashboard,
            self.customers,
            self.products,
            self.invoices,
            self.settings,
            self.backup,
        ]
        for page in self.pages:
            wrapper = QWidget()
            wrapper_layout = QVBoxLayout(wrapper)
            wrapper_layout.setContentsMargins(28, 24, 28, 24)
            wrapper_layout.addWidget(page)
            self.stack.addWidget(wrapper)
        layout.addWidget(sidebar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.navigation.currentRowChanged.connect(self._change_page)
        for page in (self.customers, self.products, self.invoices, self.settings, self.backup):
            page.data_changed.connect(self.refresh_all)
        self.navigation.setCurrentRow(0)
        self.refresh_all()

    def _change_page(self, index: int) -> None:
        if index < 0:
            return
        self.stack.setCurrentIndex(index)
        refresh = getattr(self.pages[index], "refresh", None)
        if refresh:
            refresh()

    def refresh_all(self) -> None:
        for page in self.pages:
            refresh = getattr(page, "refresh", None)
            if refresh:
                refresh()
