from __future__ import annotations

from invoicedesk.validators import ValidationError
from tests.helpers import DatabaseTestCase


class ProductTests(DatabaseTestCase):
    def test_product_creation(self) -> None:
        product_id = self.create_product()
        product = self.products.get(product_id)
        self.assertEqual(product["unit_price"], "125.5")
        self.assertEqual(product["item_type"], "Service")

    def test_duplicate_sku_rejection(self) -> None:
        self.create_product()
        with self.assertRaisesRegex(ValidationError, "unique"):
            self.create_product("Second service", "SRV-001")

    def test_multiple_blank_skus_are_allowed(self) -> None:
        self.create_product("One", None)
        self.create_product("Two", None)
        self.assertEqual(len(self.products.list()), 2)

    def test_product_update_and_activation(self) -> None:
        product_id = self.create_product()
        product = self.products.get(product_id)
        product.update({"unit_price": "150", "active": False})
        self.products.update(product_id, product)
        self.assertEqual(self.products.get(product_id)["unit_price"], "150")
        self.assertEqual(len(self.products.list(active_only=True)), 0)
        self.products.set_active(product_id, True)
        self.assertEqual(len(self.products.list(active_only=True)), 1)

    def test_deleting_used_product_preserves_invoice_item(self) -> None:
        customer_id = self.create_customer()
        product_id = self.create_product()
        invoice_id = self.invoices.create(self.invoice_data(customer_id, product_id))
        self.products.delete(product_id)
        invoice = self.invoices.get(invoice_id)
        self.assertIsNone(invoice["items"][0]["product_id"])
        self.assertEqual(invoice["items"][0]["description"], "Consulting")
