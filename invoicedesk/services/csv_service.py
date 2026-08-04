from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable

from ..config import OUTPUT_DIR
from ..validators import ValidationError


def _write_csv(path: Path, headers: list[str], rows: Iterable[Iterable[Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)
    return path


class CsvService:
    def __init__(
        self,
        customer_repository: Any,
        product_repository: Any,
        invoice_service: Any,
    ):
        self.customers = customer_repository
        self.products = product_repository
        self.invoices = invoice_service

    def export_customers(self, path: str | Path | None = None) -> Path:
        rows = self.customers.list()
        destination = Path(path or OUTPUT_DIR / "customers.csv")
        headers = [
            "Full Name",
            "Company",
            "Phone",
            "Email",
            "Address",
            "Tax ID",
            "Notes",
            "Created At",
            "Invoice Count",
        ]
        values = (
            [
                row["full_name"],
                row["company_name"],
                row["phone"],
                row["email"],
                row["address"],
                row["tax_id"],
                row["notes"],
                row["created_at"],
                row["invoice_count"],
            ]
            for row in rows
        )
        return _write_csv(destination, headers, values)

    def export_products(self, path: str | Path | None = None) -> Path:
        rows = self.products.list()
        destination = Path(path or OUTPUT_DIR / "products.csv")
        headers = ["Name", "SKU", "Type", "Unit", "Unit Price", "Description", "Active"]
        values = (
            [
                row["name"],
                row["sku"] or "",
                row["item_type"],
                row["unit"],
                row["unit_price"],
                row["description"],
                "Yes" if row["active"] else "No",
            ]
            for row in rows
        )
        return _write_csv(destination, headers, values)

    def export_invoice_list(self, path: str | Path | None = None) -> Path:
        rows = self.invoices.list()
        destination = Path(path or OUTPUT_DIR / "invoices.csv")
        headers = [
            "Invoice Number",
            "Customer",
            "Issue Date",
            "Due Date",
            "Status",
            "Subtotal",
            "Discount",
            "Tax",
            "Grand Total",
        ]
        values = (
            [
                row["invoice_number"],
                row["customer_name"],
                row["issue_date"],
                row["due_date"] or "",
                row["status"],
                row["subtotal"],
                row["discount_amount"],
                row["tax_amount"],
                row["grand_total"],
            ]
            for row in rows
        )
        return _write_csv(destination, headers, values)

    def export_invoice(self, invoice_id: int, path: str | Path | None = None) -> Path:
        invoice = self.invoices.get(invoice_id)
        if not invoice:
            raise ValidationError("Invoice not found.")
        destination = Path(path or OUTPUT_DIR / f"{invoice['invoice_number']}.csv")
        headers = [
            "Invoice Number",
            "Customer",
            "Issue Date",
            "Due Date",
            "Status",
            "Description",
            "Quantity",
            "Unit Price",
            "Line Total",
        ]
        values = (
            [
                invoice["invoice_number"],
                invoice["customer_name"],
                invoice["issue_date"],
                invoice["due_date"] or "",
                invoice["status"],
                item["description"],
                item["quantity"],
                item["unit_price"],
                item["line_total"],
            ]
            for item in invoice["items"]
        )
        return _write_csv(destination, headers, values)
