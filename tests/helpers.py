from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from invoicedesk.database import Database
from invoicedesk.repositories import CustomerRepository, ProductRepository, SettingsRepository
from invoicedesk.services.invoice_service import InvoiceService


class DatabaseTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.database = Database(self.root / "data" / "test.db")
        self.database.initialize()
        self.customers = CustomerRepository(self.database)
        self.products = ProductRepository(self.database)
        self.settings = SettingsRepository(self.database)
        self.invoices = InvoiceService(self.database)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def create_customer(self, name: str = "Ada Lovelace") -> int:
        return self.customers.create(
            {
                "full_name": name,
                "company_name": "Analytical Engines",
                "phone": "+1 555 0100",
                "email": "ada@example.com",
                "address": "London",
                "tax_id": "TX-100",
                "notes": "Preferred customer",
            }
        )

    def create_product(
        self, name: str = "Consulting", sku: str | None = "SRV-001"
    ) -> int:
        return self.products.create(
            {
                "name": name,
                "sku": sku,
                "item_type": "Service",
                "unit": "hour",
                "unit_price": "125.50",
                "description": "Professional consulting",
                "active": True,
            }
        )

    def invoice_data(self, customer_id: int, product_id: int | None = None) -> dict:
        return {
            "customer_id": customer_id,
            "issue_date": "2026-08-01",
            "due_date": "2026-08-15",
            "status": "Draft",
            "discount_type": "Percentage",
            "discount_value": "10",
            "tax_rate": "9",
            "notes": "Thank you",
            "items": [
                {
                    "product_id": product_id,
                    "description": "Consulting",
                    "quantity": "2",
                    "unit_price": "125.50",
                }
            ],
        }
