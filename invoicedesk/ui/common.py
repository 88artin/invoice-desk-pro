from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QTableWidget,
    QWidget,
)


def configure_table(table: QTableWidget) -> None:
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setStretchLastSection(True)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)


def selected_id(table: QTableWidget) -> int | None:
    row = table.currentRow()
    if row < 0 or not table.item(row, 0):
        return None
    value = table.item(row, 0).data(Qt.ItemDataRole.UserRole)
    return int(value) if value is not None else None


def show_error(parent: QWidget, error: Exception | str) -> None:
    QMessageBox.critical(parent, "InvoiceDesk Pro", str(error))


def show_success(parent: QWidget, message: str) -> None:
    QMessageBox.information(parent, "InvoiceDesk Pro", message)


def confirm(parent: QWidget, message: str, *, title: str = "Confirm") -> bool:
    return (
        QMessageBox.question(
            parent,
            title,
            message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        == QMessageBox.StandardButton.Yes
    )


def save_csv_path(parent: QWidget, suggested: str) -> Path | None:
    filename, _ = QFileDialog.getSaveFileName(
        parent, "Export CSV", suggested, "CSV files (*.csv)"
    )
    return Path(filename) if filename else None


def guarded(parent: QWidget, action: Callable[[], None]) -> None:
    try:
        action()
    except Exception as exc:
        show_error(parent, exc)
