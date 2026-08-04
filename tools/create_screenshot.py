"""Create the README screenshot from a temporary sample database."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication

from app import build_window, configure_application


def main() -> None:
    application = QApplication.instance() or QApplication([])
    configure_application(application)
    with tempfile.TemporaryDirectory() as temporary:
        window = build_window(Path(temporary) / "showcase.db")
        customers = window.customers.repository
        products = window.products.repository
        invoices = window.invoices.invoice_service
        settings = window.settings.repository
        settings.set_many(
            {
                "company_name": "Northstar Studio",
                "default_currency": "USD",
                "default_tax_rate": "9",
            }
        )
        customer_ids = [
            customers.create(
                {
                    "full_name": name,
                    "company_name": company,
                    "email": email,
                }
            )
            for name, company, email in (
                ("Olivia Martin", "Oriel Foods", "olivia@example.com"),
                ("Ethan Williams", "Willow Labs", "ethan@example.com"),
                ("Sophia Chen", "Cedar & Co.", "sophia@example.com"),
                ("Noah Davis", "Davis Design", "noah@example.com"),
                ("Mia Garcia", "Mia Retail", "mia@example.com"),
                ("Lucas Brown", "Brown Consulting", "lucas@example.com"),
            )
        ]
        product_ids = [
            products.create(
                {
                    "name": name,
                    "sku": sku,
                    "item_type": item_type,
                    "unit": unit,
                    "unit_price": price,
                    "description": name,
                    "active": True,
                }
            )
            for name, sku, item_type, unit, price in (
                ("Brand strategy", "SRV-101", "Service", "hour", "145"),
                ("Website design", "SRV-102", "Service", "service", "2400"),
                ("Printed catalog", "PRD-201", "Product", "pcs", "32.50"),
                ("Support retainer", "SRV-103", "Service", "day", "650"),
            )
        ]
        statuses = ("Paid", "Unpaid", "Draft", "Paid", "Cancelled", "Paid")
        dates = ("2026-08-01", "2026-07-29", "2026-07-26", "2026-07-22", "2026-07-18", "2026-07-14")
        for index, (status, issue_date) in enumerate(zip(statuses, dates)):
            invoices.create(
                {
                    "customer_id": customer_ids[index],
                    "issue_date": issue_date,
                    "due_date": issue_date,
                    "status": status,
                    "discount_type": "Percentage" if index == 0 else None,
                    "discount_value": "5" if index == 0 else "0",
                    "tax_rate": "9",
                    "notes": "Thank you for your business.",
                    "items": [
                        {
                            "product_id": product_ids[index % len(product_ids)],
                            "description": ("Creative services package" if index == 0 else "Professional services"),
                            "quantity": str(index + 1),
                            "unit_price": str(425 + index * 110),
                        }
                    ],
                }
            )
        window.refresh_all()
        window.resize(1380, 860)
        window.show()
        application.processEvents()
        destination = ROOT / "docs" / "screenshot.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not window.grab().save(str(destination), "PNG"):
            raise RuntimeError("Unable to save screenshot")
        window.close()
        print(f"Generated {destination}")


if __name__ == "__main__":
    main()
