from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation


class ValidationError(ValueError):
    """Raised when user-provided business data is invalid."""


def required_text(value: object, label: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValidationError(f"{label} is required.")
    return text


def optional_email(value: object) -> str:
    email = str(value or "").strip()
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError("Enter a valid email address.")
    return email


def decimal_value(value: object, label: str, *, minimum: Decimal | None = None) -> Decimal:
    try:
        result = Decimal(str(value).strip())
    except (InvalidOperation, AttributeError):
        raise ValidationError(f"{label} must be a valid number.") from None
    if not result.is_finite():
        raise ValidationError(f"{label} must be a finite number.")
    if minimum is not None and result < minimum:
        raise ValidationError(f"{label} must be at least {minimum}.")
    return result


def percentage(value: object, label: str) -> Decimal:
    result = decimal_value(value, label)
    if result < 0 or result > 100:
        raise ValidationError(f"{label} must be between 0 and 100.")
    return result


def validate_dates(issue_date: str, due_date: str | None) -> None:
    try:
        issue = date.fromisoformat(issue_date)
        due = date.fromisoformat(due_date) if due_date else None
    except ValueError:
        raise ValidationError("Invoice dates must use YYYY-MM-DD format.") from None
    if due and due < issue:
        raise ValidationError("Due date cannot be earlier than issue date.")
