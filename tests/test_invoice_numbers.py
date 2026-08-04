from __future__ import annotations

from invoicedesk.validators import ValidationError
from tests.helpers import DatabaseTestCase


class InvoiceServiceTests(DatabaseTestCase):
    def test_invoice_number_sequence(self) -> None:
        customer_id = self.create_customer()
        first = self.invoices.create(self.invoice_data(customer_id))
        second = self.invoices.create(self.invoice_data(customer_id))
        self.assertEqual(self.invoices.get(first)["invoice_number"], "INV-2026-0001")
        self.assertEqual(self.invoices.get(second)["invoice_number"], "INV-2026-0002")

    def test_configurable_prefix_and_year(self) -> None:
        self.settings.set_many({"invoice_prefix": "BILL"})
        customer_id = self.create_customer()
        data = self.invoice_data(customer_id)
        data["issue_date"] = "2027-01-01"
        data["due_date"] = "2027-01-15"
        invoice_id = self.invoices.create(data)
        self.assertEqual(self.invoices.get(invoice_id)["invoice_number"], "BILL-2027-0001")

    def test_invoice_save_with_multiple_items(self) -> None:
        customer_id = self.create_customer()
        data = self.invoice_data(customer_id)
        data["items"].append(
            {
                "description": "Hosting",
                "quantity": "12",
                "unit_price": "10",
            }
        )
        invoice_id = self.invoices.create(data)
        invoice = self.invoices.get(invoice_id)
        self.assertEqual(len(invoice["items"]), 2)
        self.assertEqual(invoice["subtotal"], "371")

    def test_invoice_update_replaces_items_transactionally(self) -> None:
        customer_id = self.create_customer()
        invoice_id = self.invoices.create(self.invoice_data(customer_id))
        updated = self.invoice_data(customer_id)
        updated["items"] = [
            {"description": "Replacement", "quantity": "3", "unit_price": "10"}
        ]
        self.invoices.update(invoice_id, updated)
        invoice = self.invoices.get(invoice_id)
        self.assertEqual(len(invoice["items"]), 1)
        self.assertEqual(invoice["items"][0]["description"], "Replacement")

    def test_invalid_invoice_rejection(self) -> None:
        with self.assertRaises(ValidationError):
            self.invoices.create(self.invoice_data(0))
        customer_id = self.create_customer()
        data = self.invoice_data(customer_id)
        data["due_date"] = "2026-07-31"
        with self.assertRaises(ValidationError):
            self.invoices.create(data)

    def test_paid_deletion_requires_confirmation(self) -> None:
        customer_id = self.create_customer()
        data = self.invoice_data(customer_id)
        data["status"] = "Paid"
        invoice_id = self.invoices.create(data)
        with self.assertRaisesRegex(ValidationError, "confirmation"):
            self.invoices.delete(invoice_id)
        self.invoices.delete(invoice_id, confirm_paid=True)
        self.assertIsNone(self.invoices.get(invoice_id))

    def test_non_draft_unpaid_invoice_cannot_be_deleted(self) -> None:
        customer_id = self.create_customer()
        data = self.invoice_data(customer_id)
        data["status"] = "Unpaid"
        invoice_id = self.invoices.create(data)
        with self.assertRaisesRegex(ValidationError, "Only Draft"):
            self.invoices.delete(invoice_id)

    def test_dashboard_statistics(self) -> None:
        customer_id = self.create_customer()
        self.create_product()
        paid = self.invoice_data(customer_id)
        paid["status"] = "Paid"
        self.invoices.create(paid)
        unpaid = self.invoice_data(customer_id)
        unpaid["status"] = "Unpaid"
        self.invoices.create(unpaid)
        stats = self.invoices.dashboard()
        self.assertEqual(stats["customers"], 1)
        self.assertEqual(stats["products"], 1)
        self.assertEqual(stats["invoices"], 2)
        self.assertEqual(stats["unpaid"], 1)
        self.assertEqual(stats["revenue"], "246.23")
