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
    """
    CREATE TABLE IF NOT EXISTS participation_enrollments (
        id BIGSERIAL PRIMARY KEY,
        enrollment_ref VARCHAR(40) NOT NULL UNIQUE,
        full_name VARCHAR(120) NOT NULL,
        email VARCHAR(180) NOT NULL,
        business_name VARCHAR(160),
        country_code VARCHAR(100) NOT NULL,
        product_id VARCHAR(80) NOT NULL,
        product_name VARCHAR(180) NOT NULL,
        product_url TEXT,
        sales_platform VARCHAR(120) NOT NULL,
        platform_account_ref VARCHAR(180),
        payout_currency VARCHAR(24) NOT NULL,
        disclosure_version VARCHAR(40) NOT NULL,
        disclosure_acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
        setup_only_acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
        status VARCHAR(20) NOT NULL DEFAULT 'pending'
            CHECK (status IN ('pending', 'reviewing', 'agreement_required', 'approved', 'declined')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_enrollments_created_idx ON participation_enrollments (created_at DESC)",
    "CREATE INDEX IF NOT EXISTS participation_enrollments_email_idx ON participation_enrollments (email)",
    "ALTER TABLE participation_enrollments ALTER COLUMN country_code TYPE VARCHAR(100)",
    "ALTER TABLE participation_enrollments ALTER COLUMN sales_platform TYPE VARCHAR(120)",
    "ALTER TABLE participation_enrollments ALTER COLUMN payout_currency TYPE VARCHAR(24)",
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


def create_participation_enrollment(data):
    """Store a setup request; this does not authorize billing or payouts."""
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO participation_enrollments (
                enrollment_ref, full_name, email, business_name, country_code,
                product_id, product_name, product_url, sales_platform,
                platform_account_ref, payout_currency, disclosure_version,
                disclosure_acknowledged, setup_only_acknowledged
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            RETURNING id, enrollment_ref, status, created_at
            """,
            (
                data["enrollment_ref"], data["full_name"], data["email"],
                data["business_name"], data["country_code"], data["product_id"],
                data["product_name"], data["product_url"], data["sales_platform"],
                data["platform_account_ref"], data["payout_currency"],
                data["disclosure_version"], data["disclosure_acknowledged"],
                data["setup_only_acknowledged"],
            ),
        ).fetchone()


def list_participation_enrollments(limit=100):
    with connection() as conn:
        return conn.execute(
            """
            SELECT id, enrollment_ref, full_name, email, business_name,
                   country_code, product_id, product_name, product_url,
                   sales_platform, platform_account_ref, payout_currency,
                   disclosure_version, disclosure_acknowledged,
                   setup_only_acknowledged, status, created_at, updated_at
            FROM participation_enrollments
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def update_participation_enrollment_status(enrollment_id, status):
    with connection() as conn:
        return conn.execute(
            """
            UPDATE participation_enrollments
            SET status = %s, updated_at = NOW()
            WHERE id = %s
            RETURNING id, enrollment_ref, status, updated_at
            """,
            (status, enrollment_id),
        ).fetchone()
