from __future__ import annotations

import sqlite3
from datetime import datetime
from decimal import Decimal
from typing import Any

from .database import Database
from .validators import ValidationError, decimal_value, optional_email, required_text


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


def decimal_string(value: Decimal | str | int) -> str:
    number = Decimal(str(value))
    if number == 0:
        return "0"
    return format(number.normalize(), "f")


class CustomerRepository:
    def __init__(self, database: Database):
        self.database = database

    def create(self, data: dict[str, Any]) -> int:
        full_name = required_text(data.get("full_name"), "Full name")
        email = optional_email(data.get("email"))
        with self.database.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO customers
                   (full_name, company_name, phone, email, address, tax_id, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    full_name,
                    str(data.get("company_name") or "").strip(),
                    str(data.get("phone") or "").strip(),
                    email,
                    str(data.get("address") or "").strip(),
                    str(data.get("tax_id") or "").strip(),
                    str(data.get("notes") or "").strip(),
                    now_iso(),
                ),
            )
            return int(cursor.lastrowid)

    def update(self, customer_id: int, data: dict[str, Any]) -> None:
        full_name = required_text(data.get("full_name"), "Full name")
        email = optional_email(data.get("email"))
        with self.database.connect() as connection:
            cursor = connection.execute(
                """UPDATE customers SET full_name=?, company_name=?, phone=?, email=?,
                   address=?, tax_id=?, notes=? WHERE id=?""",
                (
                    full_name,
                    str(data.get("company_name") or "").strip(),
                    str(data.get("phone") or "").strip(),
                    email,
                    str(data.get("address") or "").strip(),
                    str(data.get("tax_id") or "").strip(),
                    str(data.get("notes") or "").strip(),
                    customer_id,
                ),
            )
            if not cursor.rowcount:
                raise ValidationError("Customer not found.")

    def delete(self, customer_id: int) -> None:
        with self.database.connect() as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM invoices WHERE customer_id=?", (customer_id,)
            ).fetchone()[0]
            if count:
                raise ValidationError("This customer has invoices and cannot be deleted.")
            cursor = connection.execute("DELETE FROM customers WHERE id=?", (customer_id,))
            if not cursor.rowcount:
                raise ValidationError("Customer not found.")

    def get(self, customer_id: int) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """SELECT c.*, COUNT(i.id) AS invoice_count
                   FROM customers c LEFT JOIN invoices i ON i.customer_id=c.id
                   WHERE c.id=? GROUP BY c.id""",
                (customer_id,),
            ).fetchone()
            return dict(row) if row else None

    def list(self, search: str = "") -> list[dict[str, Any]]:
        term = f"%{search.strip()}%"
        with self.database.connect() as connection:
            rows = connection.execute(
                """SELECT c.*, COUNT(i.id) AS invoice_count
                   FROM customers c LEFT JOIN invoices i ON i.customer_id=c.id
                   WHERE c.full_name LIKE ? OR c.company_name LIKE ? OR c.phone LIKE ?
                         OR c.email LIKE ?
                   GROUP BY c.id ORDER BY c.full_name COLLATE NOCASE""",
                (term, term, term, term),
            ).fetchall()
            return [dict(row) for row in rows]


class ProductRepository:
    VALID_TYPES = {"Product", "Service"}

    def __init__(self, database: Database):
        self.database = database

    def _values(self, data: dict[str, Any]) -> tuple[Any, ...]:
        name = required_text(data.get("name"), "Name")
        item_type = str(data.get("item_type") or "")
        if item_type not in self.VALID_TYPES:
            raise ValidationError("Type must be Product or Service.")
        unit = required_text(data.get("unit"), "Unit")
        unit_price = decimal_value(data.get("unit_price"), "Unit price", minimum=Decimal("0"))
        sku = str(data.get("sku") or "").strip() or None
        return (
            name,
            sku,
            item_type,
            unit,
            decimal_string(unit_price),
            str(data.get("description") or "").strip(),
            int(bool(data.get("active", True))),
        )

    def create(self, data: dict[str, Any]) -> int:
        try:
            with self.database.connect() as connection:
                cursor = connection.execute(
                    """INSERT INTO products
                       (name, sku, item_type, unit, unit_price, description, active, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (*self._values(data), now_iso()),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            if "sku" in str(exc).lower():
                raise ValidationError("SKU must be unique.") from None
            raise

    def update(self, product_id: int, data: dict[str, Any]) -> None:
        try:
            with self.database.connect() as connection:
                cursor = connection.execute(
                    """UPDATE products SET name=?, sku=?, item_type=?, unit=?, unit_price=?,
                       description=?, active=? WHERE id=?""",
                    (*self._values(data), product_id),
                )
                if not cursor.rowcount:
                    raise ValidationError("Product or service not found.")
        except sqlite3.IntegrityError as exc:
            if "sku" in str(exc).lower():
                raise ValidationError("SKU must be unique.") from None
            raise

    def delete(self, product_id: int) -> None:
        with self.database.connect() as connection:
            cursor = connection.execute("DELETE FROM products WHERE id=?", (product_id,))
            if not cursor.rowcount:
                raise ValidationError("Product or service not found.")

    def get(self, product_id: int) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
            return dict(row) if row else None

    def list(self, search: str = "", active_only: bool = False) -> list[dict[str, Any]]:
        term = f"%{search.strip()}%"
        active_clause = "AND active=1" if active_only else ""
        with self.database.connect() as connection:
            rows = connection.execute(
                f"""SELECT * FROM products
                    WHERE (name LIKE ? OR COALESCE(sku, '') LIKE ? OR description LIKE ?)
                    {active_clause}
                    ORDER BY active DESC, name COLLATE NOCASE""",
                (term, term, term),
            ).fetchall()
            return [dict(row) for row in rows]

    def set_active(self, product_id: int, active: bool) -> None:
        with self.database.connect() as connection:
            connection.execute(
                "UPDATE products SET active=? WHERE id=?", (int(active), product_id)
            )


class SettingsRepository:
    def __init__(self, database: Database):
        self.database = database

    def all(self) -> dict[str, str]:
        with self.database.connect() as connection:
            return {
                row["key"]: row["value"] or ""
                for row in connection.execute("SELECT key, value FROM settings")
            }

    def get(self, key: str, default: str = "") -> str:
        with self.database.connect() as connection:
            row = connection.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return (row[0] if row else default) or default

    def set_many(self, values: dict[str, Any]) -> None:
        with self.database.connect() as connection:
            connection.executemany(
                """INSERT INTO settings(key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value=excluded.value""",
                [(key, str(value or "")) for key, value in values.items()],
            )
