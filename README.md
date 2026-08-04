# InvoiceDesk Pro

InvoiceDesk Pro is a production-ready, offline Windows desktop application for
small-business customer, catalog, and invoice management. It combines a modern
PySide6 interface with SQLite storage, exact `Decimal` calculations, branded PDF
invoices, Excel-friendly CSV exports, and validated backup and restore.

Current release: **v1.0.0**

![InvoiceDesk Pro dashboard](docs/screenshot.png)

## Features

- Dashboard with customer, active catalog, invoice, paid-revenue, unpaid, recent
  invoice, and status metrics
- Complete customer CRUD, search, invoice counts, validation, and protected
  deletion when invoices exist
- Product and service CRUD, optional unique SKU, units, pricing, search, and
  activate/deactivate controls
- Multi-line invoice editor with customer and catalog selection, custom lines,
  dates, notes, status, fixed or percentage discounts, and tax
- Safe sequential invoice numbers in the `INV-YYYY-0001` format with a
  configurable prefix
- Exact `Decimal` money calculations using `ROUND_HALF_UP`; no floating-point
  arithmetic is used for financial values
- Professional ReportLab PDF export with optional company logo and direct-open
  action
- UTF-8 BOM CSV export for customers, products, the invoice list, and individual
  invoices
- Company settings stored in SQLite, including currency, tax, logo, prefix, and
  PDF output folder
- Timestamped SQLite backups, integrity and schema validation, automatic safety
  backup before restore, and full UI refresh
- A Windows-friendly, console-free PyInstaller configuration
- 37 isolated unit tests that use temporary databases only

## Technology

- Python 3.12+
- PySide6 6.8+
- SQLite through Python's standard `sqlite3` module
- ReportLab 4.2+
- `unittest`
- PyInstaller

The application is local-first: it needs no web server, cloud account, or
internet connection. Business data stays in the local `data` directory unless
the operator explicitly exports or backs it up.

## Install and run

From PowerShell:

```powershell
git clone <repository-url> invoice-desk-pro
cd invoice-desk-pro
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

The database is created automatically at `data\invoice_desk.db` on first run.
The program supports maximize and has a minimum window size of 1200 × 760.

## Run tests

```powershell
python -m unittest discover -s tests -v
python -m compileall -q app.py invoicedesk
```

All tests use temporary directories and never touch the real user database.

## Build the Windows EXE

Install PyInstaller into the active virtual environment:

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --windowed --onefile --name InvoiceDeskPro --icon assets\icon.ico --add-data "assets;assets" app.py
```

The executable is written to `dist\InvoiceDeskPro.exe`. A checked-in spec is
also available:

```powershell
python -m PyInstaller --noconfirm --clean InvoiceDeskPro.spec
```

For a frozen build, the application creates `data`, `output`, and `backups`
beside the EXE. Keep the EXE in a folder where the current Windows user has
write permission.

## Invoice calculations

For each line:

```text
line total = quantity × unit price
```

For an invoice:

```text
subtotal        = sum(line totals)
discount amount = fixed amount or subtotal × percentage / 100
taxable amount  = subtotal - discount amount
tax amount      = taxable amount × tax rate / 100
grand total     = taxable amount + tax amount
```

Every input is converted to `Decimal`, calculated with `ROUND_HALF_UP`, and
stored as a normalized string in SQLite.

## Project structure

```text
invoice-desk-pro/
├── app.py
├── InvoiceDeskPro.spec
├── assets/
│   ├── icon.ico
│   ├── logo.png
│   └── styles.qss
├── data/
├── output/
├── backups/
├── docs/
│   └── screenshot.png
├── invoicedesk/
│   ├── database.py
│   ├── repositories.py
│   ├── validators.py
│   ├── services/
│   └── ui/
├── tests/
└── .github/workflows/tests.yml
```

## Backup and restore

Use **Backup & Restore** in the sidebar. Backups are timestamped like:

```text
invoice_desk_backup_2026-08-01_220500_123456.db
```

Before restore, InvoiceDesk Pro validates SQLite integrity and required tables,
asks for confirmation, creates a safety backup of the current database, replaces
the database, and refreshes every page.

## Privacy and security

InvoiceDesk Pro does not transmit data. The SQLite database, generated
documents, and backups are ignored by Git. Backups contain the same sensitive
business data as the main database; store them in an access-controlled location.

## Limitations

- v1.0.0 is designed for a single local operator, not concurrent multi-user use.
- Local data is not encrypted at rest.
- ReportLab's built-in fonts are optimized for Latin text. Complex-script PDF
  output requires configuring and embedding an appropriate font in a customized
  build.
- Tax compliance, invoice retention, and required invoice fields vary by
  jurisdiction; review local requirements before production use.

## License

Released under the [MIT License](LICENSE).
