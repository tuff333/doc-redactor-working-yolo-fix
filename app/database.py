import sqlite3
from flask import current_app

def get_conn():
    """
    Open a SQLite connection using the DATABASE path from app config.
    Row factory returns dict-like rows.
    """
    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Initialize all required tables for the redactor app.
    Safe to call multiple times.
    """
    with get_conn() as conn:
        c = conn.cursor()

        # Documents table: uploaded PDFs
        c.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                original_name TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)

        # Redactions table: final redacted outputs
        c.execute("""
            CREATE TABLE IF NOT EXISTS redactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                redacted_filename TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id)
            )
        """)

        # History table: actions performed
        c.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id)
            )
        """)

        # Settings table (optional, in addition to settings.json)
        c.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        conn.commit()
