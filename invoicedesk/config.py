from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "InvoiceDesk Pro"
APP_VERSION = "1.0.0"


def application_root() -> Path:
    """Return a writable application root for source and frozen builds."""
    override = os.environ.get("INVOICEDESK_HOME")
    if override:
        return Path(override).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


ROOT_DIR = application_root()
ASSET_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR)) / "assets"
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "output"
BACKUP_DIR = ROOT_DIR / "backups"
DATABASE_PATH = DATA_DIR / "invoice_desk.db"


def ensure_directories() -> None:
    for directory in (DATA_DIR, OUTPUT_DIR, BACKUP_DIR):
        directory.mkdir(parents=True, exist_ok=True)
