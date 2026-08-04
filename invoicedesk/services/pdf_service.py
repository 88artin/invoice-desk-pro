from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ..config import OUTPUT_DIR
from ..validators import ValidationError


def _safe_filename(invoice_number: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", invoice_number) + ".pdf"


def _format_amount(value: Any, currency: str) -> str:
    amount = Decimal(str(value or "0"))
    return f"{amount:,.2f} {currency}"


class PdfService:
    def __init__(self, invoice_service: Any, settings_repository: Any):
        self.invoice_service = invoice_service
        self.settings_repository = settings_repository

    def generate(self, invoice_id: int, output_dir: str | Path | None = None) -> Path:
        invoice = self.invoice_service.get(invoice_id)
        if not invoice:
            raise ValidationError("Invoice not found.")
        settings = self.settings_repository.all()
        configured = settings.get("pdf_output_directory", "").strip()
        destination = Path(output_dir or configured or OUTPUT_DIR).expanduser()
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / _safe_filename(invoice["invoice_number"])

        styles = getSampleStyleSheet()
        styles.add(
            ParagraphStyle(
                name="InvoiceTitle",
                parent=styles["Title"],
                textColor=colors.HexColor("#1769E0"),
                fontSize=24,
                leading=28,
                alignment=TA_RIGHT,
            )
        )
        styles.add(
            ParagraphStyle(
                name="RightSmall",
                parent=styles["BodyText"],
                alignment=TA_RIGHT,
                fontSize=9,
                leading=13,
            )
        )
        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title=invoice["invoice_number"],
            author=settings.get("company_name", "InvoiceDesk Pro"),
        )
        story: list[Any] = []

        logo: Any = Spacer(1, 1)
        logo_path = Path(settings.get("logo_path", "")).expanduser()
        if settings.get("logo_path") and logo_path.is_file():
            try:
                logo = Image(str(logo_path), width=28 * mm, height=28 * mm, kind="proportional")
            except Exception:
                logo = Spacer(1, 1)
        company_lines = [
            f"<b>{settings.get('company_name') or 'Your Company'}</b>",
            settings.get("company_address", ""),
            " | ".join(
                value
                for value in (
                    settings.get("company_phone", ""),
                    settings.get("company_email", ""),
                )
                if value
            ),
            f"Tax ID: {settings.get('tax_id')}" if settings.get("tax_id") else "",
        ]
        header = Table(
            [
                [
                    logo,
                    Paragraph("<br/>".join(filter(None, company_lines)), styles["BodyText"]),
                    Paragraph(
                        f"INVOICE<br/><font size='11'>{invoice['invoice_number']}</font>",
                        styles["InvoiceTitle"],
                    ),
                ]
            ],
            colWidths=[32 * mm, 82 * mm, 58 * mm],
        )
        header.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (2, 0), (2, 0), "RIGHT"),
                    ("LINEBELOW", (0, 0), (-1, -1), 1.2, colors.HexColor("#1769E0")),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        story.extend([header, Spacer(1, 8 * mm)])

        customer_lines = [
            "<b>Bill to</b>",
            invoice["customer_name"],
            invoice.get("company_name") or "",
            invoice.get("customer_address") or "",
            invoice.get("customer_email") or "",
            invoice.get("customer_phone") or "",
            (
                f"Tax ID: {invoice.get('customer_tax_id')}"
                if invoice.get("customer_tax_id")
                else ""
            ),
        ]
        metadata = [
            ["Issue date", invoice["issue_date"]],
            ["Due date", invoice.get("due_date") or "—"],
            ["Status", invoice["status"]],
        ]
        info_table = Table(
            [
                [
                    Paragraph("<br/>".join(filter(None, customer_lines)), styles["BodyText"]),
                    Table(metadata, colWidths=[26 * mm, 35 * mm]),
                ]
            ],
            colWidths=[108 * mm, 64 * mm],
        )
        info_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#F2F6FC")),
                    ("BOX", (1, 0), (1, 0), 0.5, colors.HexColor("#D8E1EE")),
                    ("LEFTPADDING", (1, 0), (1, 0), 8),
                    ("RIGHTPADDING", (1, 0), (1, 0), 8),
                    ("TOPPADDING", (1, 0), (1, 0), 8),
                    ("BOTTOMPADDING", (1, 0), (1, 0), 8),
                ]
            )
        )
        story.extend([info_table, Spacer(1, 8 * mm)])

        currency = settings.get("default_currency", "USD")
        rows = [["Description", "Qty", "Unit price", "Line total"]]
        for item in invoice["items"]:
            rows.append(
                [
                    Paragraph(item["description"], styles["BodyText"]),
                    item["quantity"],
                    _format_amount(item["unit_price"], currency),
                    _format_amount(item["line_total"], currency),
                ]
            )
        item_table = Table(rows, colWidths=[82 * mm, 20 * mm, 35 * mm, 35 * mm], repeatRows=1)
        item_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1769E0")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8E1EE")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFD")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.extend([item_table, Spacer(1, 6 * mm)])

        discount_label = "Discount"
        if invoice.get("discount_type") == "Percentage":
            discount_label += f" ({invoice['discount_value']}%)"
        totals_rows = [
            ["Subtotal", _format_amount(invoice["subtotal"], currency)],
            [discount_label, _format_amount(invoice["discount_amount"], currency)],
            [f"Tax ({invoice['tax_rate']}%)", _format_amount(invoice["tax_amount"], currency)],
            ["Grand total", _format_amount(invoice["grand_total"], currency)],
        ]
        totals = Table(totals_rows, colWidths=[42 * mm, 45 * mm], hAlign="RIGHT")
        totals.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                    ("LINEABOVE", (0, -1), (-1, -1), 1.2, colors.HexColor("#1769E0")),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, -1), (-1, -1), 11),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(totals)
        if invoice.get("notes"):
            story.extend(
                [
                    Spacer(1, 8 * mm),
                    KeepTogether(
                        [
                            Paragraph("<b>Notes</b>", styles["Heading4"]),
                            Paragraph(invoice["notes"], styles["BodyText"]),
                        ]
                    ),
                ]
            )
        story.extend(
            [
                Spacer(1, 12 * mm),
                Paragraph(
                    f"Generated by InvoiceDesk Pro • {settings.get('company_name') or 'Your Company'}",
                    styles["RightSmall"],
                ),
            ]
        )
        doc.build(story)
        return path
