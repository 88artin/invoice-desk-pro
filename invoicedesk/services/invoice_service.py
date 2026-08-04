from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from ..database import Database
from ..repositories import decimal_string, now_iso
from ..validators import (
    ValidationError,
    decimal_value,
    percentage,
    required_text,
    validate_dates,
)

MONEY = Decimal("0.01")
STATUSES = ("Draft", "Unpaid", "Paid", "Cancelled")


def money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def calculate_invoice(
    items: list[dict[str, Any]],
    discount_type: str | None = None,
    discount_value: Any = "0",
    tax_rate: Any = "0",
) -> dict[str, Any]:
    if not items:
        raise ValidationError("An invoice requires at least one item.")
    normalized_items: list[dict[str, Any]] = []
    subtotal = Decimal("0")
    for item in items:
        description = required_text(item.get("description"), "Item description")
        quantity = decimal_value(item.get("quantity"), "Quantity")
        if quantity <= 0:
            raise ValidationError("Quantity must be greater than zero.")
        unit_price = decimal_value(
            item.get("unit_price"), "Unit price", minimum=Decimal("0")
        )
        line_total = money(quantity * unit_price)
        subtotal += line_total
        normalized_items.append(
            {
                "product_id": item.get("product_id") or None,
                "description": description,
                "quantity": decimal_string(quantity),
                "unit_price": decimal_string(money(unit_price)),
                "line_total": decimal_string(line_total),
            }
        )
    subtotal = money(subtotal)
    discount_kind = discount_type if discount_type in {"Fixed", "Percentage"} else None
    if discount_kind == "Percentage":
        raw_discount = percentage(discount_value, "Percentage discount")
        discount_amount = money(subtotal * raw_discount / Decimal("100"))
    elif discount_kind == "Fixed":
        raw_discount = decimal_value(
            discount_value, "Fixed discount", minimum=Decimal("0")
        )
        discount_amount = money(raw_discount)
    else:
        raw_discount = Decimal("0")
        discount_amount = Decimal("0")
    if discount_amount > subtotal:
        raise ValidationError("Discount cannot be greater than the subtotal.")
    rate = percentage(tax_rate, "Tax rate")
    taxable = money(subtotal - discount_amount)
    tax_amount = money(taxable * rate / Decimal("100"))
    grand_total = money(taxable + tax_amount)
    return {
        "items": normalized_items,
        "subtotal": subtotal,
        "discount_type": discount_kind,
        "discount_value": raw_discount,
        "discount_amount": discount_amount,
        "taxable_amount": taxable,
        "tax_rate": rate,
        "tax_amount": tax_amount,
        "grand_total": grand_total,
    }


class InvoiceService:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def _validate_header(data: dict[str, Any]) -> None:
        if not data.get("customer_id"):
            raise ValidationError("Select a customer.")
        issue_date = required_text(data.get("issue_date"), "Issue date")
        validate_dates(issue_date, str(data.get("due_date") or "") or None)
        if data.get("status") not in STATUSES:
            raise ValidationError("Select a valid invoice status.")

    @staticmethod
    def _next_number(connection: sqlite3.Connection, prefix: str, year: int) -> str:
        safe_prefix = re.sub(r"[^A-Za-z0-9_-]", "", prefix.strip().upper()) or "INV"
        stem = f"{safe_prefix}-{year}-"
        rows = connection.execute(
            "SELECT invoice_number FROM invoices WHERE invoice_number LIKE ?",
            (f"{stem}%",),
        ).fetchall()
        highest = 0
        pattern = re.compile(rf"^{re.escape(stem)}(\d+)$")
        for row in rows:
            match = pattern.match(row[0])
            if match:
                highest = max(highest, int(match.group(1)))
        return f"{stem}{highest + 1:04d}"

    def next_invoice_number(self, issue_date: str | None = None) -> str:
        year = datetime.fromisoformat(issue_date).year if issue_date else datetime.now().year
        with self.database.connect() as connection:
            prefix_row = connection.execute(
                "SELECT value FROM settings WHERE key='invoice_prefix'"
            ).fetchone()
            return self._next_number(connection, prefix_row[0] if prefix_row else "INV", year)

    def create(self, data: dict[str, Any]) -> int:
        self._validate_header(data)
        totals = calculate_invoice(
            data.get("items") or [],
            data.get("discount_type"),
            data.get("discount_value", "0"),
            data.get("tax_rate", "0"),
        )
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            prefix_row = connection.execute(
                "SELECT value FROM settings WHERE key='invoice_prefix'"
            ).fetchone()
            year = datetime.fromisoformat(data["issue_date"]).year
            invoice_number = self._next_number(
                connection, prefix_row[0] if prefix_row else "INV", year
            )
            cursor = connection.execute(
                """INSERT INTO invoices
                   (invoice_number, customer_id, issue_date, due_date, status, subtotal,
                    discount_type, discount_value, discount_amount, tax_rate, tax_amount,
                    grand_total, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    invoice_number,
                    data["customer_id"],
                    data["issue_date"],
                    data.get("due_date") or None,
                    data["status"],
                    decimal_string(totals["subtotal"]),
                    totals["discount_type"],
                    decimal_string(totals["discount_value"]),
                    decimal_string(totals["discount_amount"]),
                    decimal_string(totals["tax_rate"]),
                    decimal_string(totals["tax_amount"]),
                    decimal_string(totals["grand_total"]),
                    str(data.get("notes") or "").strip(),
                    now_iso(),
                ),
            )
            invoice_id = int(cursor.lastrowid)
            self._insert_items(connection, invoice_id, totals["items"])
            return invoice_id

    @staticmethod
    def _insert_items(
        connection: sqlite3.Connection, invoice_id: int, items: list[dict[str, Any]]
    ) -> None:
        connection.executemany(
            """INSERT INTO invoice_items
               (invoice_id, product_id, description, quantity, unit_price, line_total)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (
                    invoice_id,
                    item["product_id"],
                    item["description"],
                    item["quantity"],
                    item["unit_price"],
                    item["line_total"],
                )
                for item in items
            ],
        )

    def update(self, invoice_id: int, data: dict[str, Any]) -> None:
        self._validate_header(data)
        totals = calculate_invoice(
            data.get("items") or [],
            data.get("discount_type"),
            data.get("discount_value", "0"),
            data.get("tax_rate", "0"),
        )
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            cursor = connection.execute(
                """UPDATE invoices SET customer_id=?, issue_date=?, due_date=?, status=?,
                   subtotal=?, discount_type=?, discount_value=?, discount_amount=?,
                   tax_rate=?, tax_amount=?, grand_total=?, notes=? WHERE id=?""",
                (
                    data["customer_id"],
                    data["issue_date"],
                    data.get("due_date") or None,
                    data["status"],
                    decimal_string(totals["subtotal"]),
                    totals["discount_type"],
                    decimal_string(totals["discount_value"]),
                    decimal_string(totals["discount_amount"]),
                    decimal_string(totals["tax_rate"]),
                    decimal_string(totals["tax_amount"]),
                    decimal_string(totals["grand_total"]),
                    str(data.get("notes") or "").strip(),
                    invoice_id,
                ),
            )
            if not cursor.rowcount:
                raise ValidationError("Invoice not found.")
            connection.execute("DELETE FROM invoice_items WHERE invoice_id=?", (invoice_id,))
            self._insert_items(connection, invoice_id, totals["items"])

    def get(self, invoice_id: int) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """SELECT i.*, c.full_name AS customer_name, c.company_name,
                          c.phone AS customer_phone, c.email AS customer_email,
                          c.address AS customer_address, c.tax_id AS customer_tax_id
                   FROM invoices i JOIN customers c ON c.id=i.customer_id WHERE i.id=?""",
                (invoice_id,),
            ).fetchone()
            if not row:
                return None
            invoice = dict(row)
            invoice["items"] = [
                dict(item)
                for item in connection.execute(
                    "SELECT * FROM invoice_items WHERE invoice_id=? ORDER BY id",
                    (invoice_id,),
                )
            ]
            return invoice

    def list(
        self,
        search: str = "",
        customer_id: int | None = None,
        status: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses = ["i.invoice_number LIKE ?"]
        params: list[Any] = [f"%{search.strip()}%"]
        if customer_id:
            clauses.append("i.customer_id=?")
            params.append(customer_id)
        if status:
            clauses.append("i.status=?")
            params.append(status)
        if date_from:
            clauses.append("i.issue_date>=?")
            params.append(date_from)
        if date_to:
            clauses.append("i.issue_date<=?")
            params.append(date_to)
        with self.database.connect() as connection:
            rows = connection.execute(
                f"""SELECT i.*, c.full_name AS customer_name
                    FROM invoices i JOIN customers c ON c.id=i.customer_id
                    WHERE {' AND '.join(clauses)}
                    ORDER BY i.issue_date DESC, i.id DESC""",
                params,
            ).fetchall()
            return [dict(row) for row in rows]

    def change_status(self, invoice_id: int, status: str) -> None:
        if status not in STATUSES:
            raise ValidationError("Select a valid invoice status.")
        with self.database.connect() as connection:
            cursor = connection.execute(
                "UPDATE invoices SET status=? WHERE id=?", (status, invoice_id)
            )
            if not cursor.rowcount:
                raise ValidationError("Invoice not found.")

    def delete(self, invoice_id: int, *, confirm_paid: bool = False) -> None:
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT status FROM invoices WHERE id=?", (invoice_id,)
            ).fetchone()
            if not row:
                raise ValidationError("Invoice not found.")
            if row["status"] == "Paid" and not confirm_paid:
                raise ValidationError("Deleting a paid invoice requires explicit confirmation.")
            if row["status"] not in {"Draft", "Paid"}:
                raise ValidationError("Only Draft invoices can be deleted.")
            connection.execute("DELETE FROM invoices WHERE id=?", (invoice_id,))

    def dashboard(self) -> dict[str, Any]:
        with self.database.connect() as connection:
            scalar = lambda sql: connection.execute(sql).fetchone()[0]
            status_rows = connection.execute(
                "SELECT status, COUNT(*) AS count FROM invoices GROUP BY status"
            ).fetchall()
            recent = connection.execute(
                """SELECT i.invoice_number, c.full_name AS customer_name, i.issue_date,
                          i.status, i.grand_total
                   FROM invoices i JOIN customers c ON c.id=i.customer_id
                   ORDER BY i.issue_date DESC, i.created_at DESC, i.id DESC LIMIT 5"""
            ).fetchall()
            revenue = sum(
                (
                    Decimal(row["grand_total"])
                    for row in connection.execute(
                        "SELECT grand_total FROM invoices WHERE status='Paid'"
                    )
                ),
                Decimal("0"),
            )
            return {
                "customers": scalar("SELECT COUNT(*) FROM customers"),
                "products": scalar("SELECT COUNT(*) FROM products WHERE active=1"),
                "invoices": scalar("SELECT COUNT(*) FROM invoices"),
                "revenue": decimal_string(revenue),
                "unpaid": scalar("SELECT COUNT(*) FROM invoices WHERE status='Unpaid'"),
                "statuses": {row["status"]: row["count"] for row in status_rows},
                "recent": [dict(row) for row in recent],
            }
