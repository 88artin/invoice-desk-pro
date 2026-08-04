from __future__ import annotations

from decimal import Decimal

from invoicedesk.services.invoice_service import calculate_invoice
from invoicedesk.validators import ValidationError
from tests.helpers import DatabaseTestCase


ITEMS = [
    {"description": "A", "quantity": "2", "unit_price": "100"},
    {"description": "B", "quantity": "1", "unit_price": "800"},
]


class InvoiceCalculationTests(DatabaseTestCase):
    def test_invoice_subtotal_calculation(self) -> None:
        result = calculate_invoice(ITEMS)
        self.assertEqual(result["subtotal"], Decimal("1000.00"))

    def test_fixed_discount_calculation(self) -> None:
        result = calculate_invoice(ITEMS, "Fixed", "100", "0")
        self.assertEqual(result["discount_amount"], Decimal("100.00"))
        self.assertEqual(result["grand_total"], Decimal("900.00"))

    def test_percentage_discount_calculation(self) -> None:
        result = calculate_invoice(ITEMS, "Percentage", "10", "0")
        self.assertEqual(result["discount_amount"], Decimal("100.00"))

    def test_tax_calculation(self) -> None:
        result = calculate_invoice(ITEMS, "Percentage", "10", "9")
        self.assertEqual(result["taxable_amount"], Decimal("900.00"))
        self.assertEqual(result["tax_amount"], Decimal("81.00"))
        self.assertEqual(result["grand_total"], Decimal("981.00"))

    def test_round_half_up_is_used(self) -> None:
        result = calculate_invoice(
            [{"description": "Tiny", "quantity": "1", "unit_price": "1.005"}]
        )
        self.assertEqual(result["subtotal"], Decimal("1.01"))

    def test_invalid_invoice_items_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            calculate_invoice([])
        with self.assertRaises(ValidationError):
            calculate_invoice([{"description": "A", "quantity": "0", "unit_price": "1"}])
        with self.assertRaises(ValidationError):
            calculate_invoice([{"description": "A", "quantity": "1", "unit_price": "-1"}])

    def test_invalid_percentages_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            calculate_invoice(ITEMS, "Percentage", "101", "0")
        with self.assertRaises(ValidationError):
            calculate_invoice(ITEMS, None, "0", "-1")
