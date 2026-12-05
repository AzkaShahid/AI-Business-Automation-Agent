import sqlite3
from contextlib import contextmanager

from app.config import DATABASE_PATH


@contextmanager
def get_connection():
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():

    with get_connection() as conn:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_key TEXT UNIQUE NOT NULL,
                customer_name TEXT,
                company TEXT,
                email TEXT,
                phone TEXT,
                requested_service TEXT,
                budget TEXT,
                status TEXT DEFAULT 'new',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS communications (
                message_id TEXT PRIMARY KEY,
                channel TEXT NOT NULL,
                sender TEXT NOT NULL,
                content TEXT NOT NULL,
                intent TEXT NOT NULL,
                priority TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)


def upsert_lead(conn, message, analysis):

    email = analysis.email
    phone = analysis.phone

    if message.channel == "gmail":
        email = message.sender

    elif message.channel == "whatsapp":
        phone = message.sender

    # Use the source identity rather than an
    # LLM-generated identity for deduplication.
    contact_key = (
        f"{message.channel}:"
        f"{message.sender.strip().lower()}"
    )

    conn.execute("""
        INSERT INTO leads (
            contact_key,
            customer_name,
            company,
            email,
            phone,
            requested_service,
            budget
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)

        ON CONFLICT(contact_key) DO UPDATE SET
            customer_name = COALESCE(
                excluded.customer_name,
                leads.customer_name
            ),
            company = COALESCE(
                excluded.company,
                leads.company
            ),
            email = COALESCE(
                excluded.email,
                leads.email
            ),
            phone = COALESCE(
                excluded.phone,
                leads.phone
            ),
            requested_service = COALESCE(
                excluded.requested_service,
                leads.requested_service
            ),
            budget = COALESCE(
                excluded.budget,
                leads.budget
            )
    """, (
        contact_key,
        analysis.customer_name,
        analysis.company,
        email,
        phone,
        analysis.requested_service,
        analysis.budget
    ))

    row = conn.execute("""
        SELECT id FROM leads
        WHERE contact_key = ?
    """, (contact_key,)).fetchone()

    return row["id"]


def get_leads():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM leads
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_communications():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                message_id,
                channel,
                sender,
                intent,
                priority,
                created_at
            FROM communications
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]