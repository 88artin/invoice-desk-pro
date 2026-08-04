from __future__ import annotations

from invoicedesk.validators import ValidationError
from tests.helpers import DatabaseTestCase


class CustomerTests(DatabaseTestCase):
    def test_customer_creation(self) -> None:
        customer_id = self.create_customer()
        customer = self.customers.get(customer_id)
        self.assertEqual(customer["full_name"], "Ada Lovelace")
        self.assertEqual(customer["invoice_count"], 0)

    def test_invalid_customer_rejection(self) -> None:
        with self.assertRaises(ValidationError):
            self.customers.create({"full_name": "  "})

    def test_invalid_email_rejection(self) -> None:
        with self.assertRaises(ValidationError):
            self.customers.create({"full_name": "Ada", "email": "not-an-email"})

    def test_customer_update(self) -> None:
        customer_id = self.create_customer()
        self.customers.update(
            customer_id,
            {"full_name": "Ada Byron", "email": "ada@byron.example"},
        )
        self.assertEqual(self.customers.get(customer_id)["full_name"], "Ada Byron")

    def test_customer_deletion(self) -> None:
        customer_id = self.create_customer()
        self.customers.delete(customer_id)
        self.assertIsNone(self.customers.get(customer_id))

    def test_customer_with_invoice_cannot_be_deleted(self) -> None:
        customer_id = self.create_customer()
        self.invoices.create(self.invoice_data(customer_id))
        with self.assertRaisesRegex(ValidationError, "has invoices"):
            self.customers.delete(customer_id)

    def test_customer_search_uses_phone_and_email(self) -> None:
        self.create_customer()
        self.assertEqual(len(self.customers.list("555 0100")), 1)
        self.assertEqual(len(self.customers.list("ada@example.com")), 1)
