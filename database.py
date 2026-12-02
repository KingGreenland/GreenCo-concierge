import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

INQUIRY_RETENTION_DAYS = 365

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS inquiries (
        id BIGSERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(160) NOT NULL,
        interest VARCHAR(120) NOT NULL,
        message TEXT NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'new'
            CHECK (status IN ('new', 'reviewing', 'waiting', 'accepted', 'closed')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS inquiries_created_at_idx ON inquiries (created_at DESC)",
    "CREATE INDEX IF NOT EXISTS inquiries_status_idx ON inquiries (status)",
)


def database_url():
    return os.environ.get("DATABASE_URL", "").strip()


@contextmanager
def connection():
    url = database_url()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(url, row_factory=dict_row, connect_timeout=5) as conn:
        yield conn


def ping():
    """Return whether PostgreSQL answers a minimal read-only health query."""
    try:
        with connection() as conn:
            row = conn.execute("SELECT 1").fetchone()
            return row is not None
    except Exception:
        # Never expose credentials, host details, or driver errors in public health output.
        return False


def initialize():
    with connection() as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(statement)
        # Enforce the approved retention window whenever the inquiry store is accessed.
        conn.execute(
            "DELETE FROM inquiries WHERE created_at < NOW() - (%s * INTERVAL '1 day')",
            (INQUIRY_RETENTION_DAYS,),
        )


def create_inquiry(name, email, interest, message):
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO inquiries (name, email, interest, message)
            VALUES (%s, %s, %s, %s)
            RETURNING id, status, created_at
            """,
            (name, email, interest, message),
        ).fetchone()


def list_inquiries(limit=100):
    with connection() as conn:
        return conn.execute(
            """
            SELECT id, name, email, interest, message, status, created_at, updated_at
            FROM inquiries
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def update_inquiry_status(inquiry_id, status):
    with connection() as conn:
        return conn.execute(
            """
            UPDATE inquiries
            SET status = %s, updated_at = NOW()
            WHERE id = %s
            RETURNING id, status, updated_at
            """,
            (status, inquiry_id),
        ).fetchone()
