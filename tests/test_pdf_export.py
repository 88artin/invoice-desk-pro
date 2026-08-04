from __future__ import annotations

import csv

from invoicedesk.services.csv_service import CsvService
from invoicedesk.services.pdf_service import PdfService
from tests.helpers import DatabaseTestCase


class ExportTests(DatabaseTestCase):
    def test_pdf_generation(self) -> None:
        customer_id = self.create_customer()
        invoice_id = self.invoices.create(self.invoice_data(customer_id))
        service = PdfService(self.invoices, self.settings)
        path = service.generate(invoice_id, self.root / "pdf")
        self.assertTrue(path.is_file())
        self.assertEqual(path.name, "INV-2026-0001.pdf")
        self.assertGreater(path.stat().st_size, 1_000)
        self.assertEqual(path.read_bytes()[:4], b"%PDF")

    def test_invoice_csv_generation_uses_utf8_bom(self) -> None:
        customer_id = self.create_customer()
        invoice_id = self.invoices.create(self.invoice_data(customer_id))
        service = CsvService(self.customers, self.products, self.invoices)
        path = service.export_invoice(invoice_id, self.root / "invoice.csv")
        self.assertEqual(path.read_bytes()[:3], b"\xef\xbb\xbf")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(rows[1][0], "INV-2026-0001")
        self.assertEqual(rows[1][5], "Consulting")

    def test_customer_product_and_invoice_list_csv_exports(self) -> None:
        customer_id = self.create_customer()
        self.create_product()
        self.invoices.create(self.invoice_data(customer_id))
        service = CsvService(self.customers, self.products, self.invoices)
        paths = [
            service.export_customers(self.root / "customers.csv"),
            service.export_products(self.root / "products.csv"),
            service.export_invoice_list(self.root / "invoices.csv"),
        ]
        self.assertTrue(all(path.is_file() and path.stat().st_size > 20 for path in paths))
