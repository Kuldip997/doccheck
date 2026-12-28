import json
import sqlite3
from contextlib import closing

from schemas import Invoice

DB_PATH = "doccheck.db"


def save_invoice(invoice: Invoice, db_path: str = DB_PATH) -> bool:
    """Save a verified invoice. Returns False if it is already stored."""
    items = json.dumps([i.model_dump(mode="json") for i in invoice.line_items])

    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_number TEXT NOT NULL,
                date TEXT NOT NULL,
                vendor_name TEXT NOT NULL,
                line_items TEXT NOT NULL,
                total_amount TEXT NOT NULL,
                UNIQUE (vendor_name, invoice_number)
            )
        """)
        cursor = conn.execute(
            "INSERT OR IGNORE INTO invoices VALUES (?, ?, ?, ?, ?)",
            (invoice.invoice_number, invoice.date, invoice.vendor_name,
             items, str(invoice.total_amount)),
        )
    return cursor.rowcount == 1