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
    """
    CREATE TABLE IF NOT EXISTS participation_products (
        product_id VARCHAR(80) PRIMARY KEY,
        enrollment_id BIGINT NOT NULL REFERENCES participation_enrollments(id) ON DELETE RESTRICT,
        product_name VARCHAR(180) NOT NULL,
        product_url TEXT,
        country VARCHAR(100) NOT NULL,
        sales_platform VARCHAR(120) NOT NULL,
        platform_account_ref VARCHAR(180),
        transaction_currency VARCHAR(24) NOT NULL,
        product_verification_status VARCHAR(24) NOT NULL DEFAULT 'pending'
            CHECK (product_verification_status IN ('pending', 'verified', 'rejected')),
        provider_coverage_status VARCHAR(24) NOT NULL DEFAULT 'pending'
            CHECK (provider_coverage_status IN ('pending', 'supported', 'unsupported', 'review_required')),
        agreement_status VARCHAR(24) NOT NULL DEFAULT 'not_accepted'
            CHECK (agreement_status IN ('not_accepted', 'draft', 'accepted', 'suspended', 'terminated', 'expired')),
        participation_rate_bps INTEGER NOT NULL DEFAULT 500 CHECK (participation_rate_bps = 500),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_products_enrollment_idx ON participation_products (enrollment_id)",
    """
    CREATE TABLE IF NOT EXISTS participation_product_review_events (
        id BIGSERIAL PRIMARY KEY,
        product_id VARCHAR(80) NOT NULL REFERENCES participation_products(product_id) ON DELETE RESTRICT,
        previous_verification_status VARCHAR(24) NOT NULL,
        new_verification_status VARCHAR(24) NOT NULL,
        previous_provider_status VARCHAR(24) NOT NULL,
        new_provider_status VARCHAR(24) NOT NULL,
        review_note TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_product_reviews_idx ON participation_product_review_events (product_id, created_at DESC)",
    """
    CREATE TABLE IF NOT EXISTS participation_agreements (
        id BIGSERIAL PRIMARY KEY,
        agreement_ref VARCHAR(48) NOT NULL UNIQUE,
        product_id VARCHAR(80) NOT NULL REFERENCES participation_products(product_id) ON DELETE RESTRICT,
        version VARCHAR(40) NOT NULL,
        terms_sha256 CHAR(64) NOT NULL,
        status VARCHAR(24) NOT NULL DEFAULT 'draft'
            CHECK (status IN ('draft', 'accepted', 'suspended', 'terminated', 'expired')),
        accepted_at TIMESTAMPTZ,
        effective_at TIMESTAMPTZ,
        expires_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (product_id, version)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS participation_transactions (
        id BIGSERIAL PRIMARY KEY,
        provider VARCHAR(120) NOT NULL,
        provider_account_ref VARCHAR(180),
        provider_event_id VARCHAR(220) NOT NULL,
        provider_transaction_id VARCHAR(220) NOT NULL,
        event_type VARCHAR(40) NOT NULL,
        product_id VARCHAR(80) NOT NULL REFERENCES participation_products(product_id) ON DELETE RESTRICT,
        agreement_id BIGINT NOT NULL REFERENCES participation_agreements(id) ON DELETE RESTRICT,
        currency VARCHAR(24) NOT NULL,
        gross_amount_minor BIGINT NOT NULL CHECK (gross_amount_minor >= 0),
        sales_tax_minor BIGINT NOT NULL DEFAULT 0 CHECK (sales_tax_minor >= 0),
        refunded_ex_tax_minor BIGINT NOT NULL DEFAULT 0 CHECK (refunded_ex_tax_minor >= 0),
        qualifying_base_minor BIGINT NOT NULL CHECK (qualifying_base_minor >= 0),
        greenco_share_minor BIGINT NOT NULL CHECK (greenco_share_minor >= 0),
        customer_remainder_minor BIGINT NOT NULL CHECK (customer_remainder_minor >= 0),
        payment_status VARCHAR(24) NOT NULL,
        settlement_status VARCHAR(24) NOT NULL DEFAULT 'pending',
        provider_event_verified BOOLEAN NOT NULL DEFAULT TRUE CHECK (provider_event_verified = TRUE),
        occurred_at TIMESTAMPTZ,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (provider, provider_event_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_transactions_product_idx ON participation_transactions (product_id, recorded_at DESC)",
    "CREATE INDEX IF NOT EXISTS participation_transactions_provider_tx_idx ON participation_transactions (provider, provider_transaction_id)",
    """
    CREATE TABLE IF NOT EXISTS participation_transaction_adjustments (
        id BIGSERIAL PRIMARY KEY,
        provider VARCHAR(120) NOT NULL,
        provider_event_id VARCHAR(220) NOT NULL,
        provider_transaction_id VARCHAR(220) NOT NULL,
        transaction_id BIGINT NOT NULL REFERENCES participation_transactions(id) ON DELETE RESTRICT,
        adjustment_type VARCHAR(24) NOT NULL
            CHECK (adjustment_type IN ('refund', 'chargeback', 'dispute', 'reversal', 'correction')),
        amount_minor BIGINT NOT NULL CHECK (amount_minor >= 0),
        currency VARCHAR(24) NOT NULL,
        reason TEXT,
        provider_event_verified BOOLEAN NOT NULL DEFAULT TRUE CHECK (provider_event_verified = TRUE),
        occurred_at TIMESTAMPTZ,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (provider, provider_event_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_adjustments_transaction_idx ON participation_transaction_adjustments (transaction_id, recorded_at DESC)",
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
    """Store a setup request and an unverified product record; no billing is authorized."""
    with connection() as conn:
        enrollment = conn.execute(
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
        conn.execute(
            """
            INSERT INTO participation_products (
                product_id, enrollment_id, product_name, product_url, country,
                sales_platform, platform_account_ref, transaction_currency
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                data["product_id"], enrollment["id"], data["product_name"],
                data["product_url"], data["country_code"], data["sales_platform"],
                data["platform_account_ref"], data["payout_currency"],
            ),
        )
        return enrollment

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


def list_participation_products(limit=200):
    with connection() as conn:
        return conn.execute(
            """
            SELECT p.product_id, p.product_name, p.country, p.sales_platform,
                   p.transaction_currency, p.product_verification_status,
                   p.provider_coverage_status, p.agreement_status,
                   p.participation_rate_bps, p.created_at, e.full_name, e.email,
                   e.enrollment_ref
            FROM participation_products p
            JOIN participation_enrollments e ON e.id = p.enrollment_id
            ORDER BY p.created_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def list_participation_transactions(limit=200):
    with connection() as conn:
        return conn.execute(
            """
            SELECT id, provider, provider_transaction_id, product_id, currency,
                   gross_amount_minor, sales_tax_minor, refunded_ex_tax_minor,
                   qualifying_base_minor, greenco_share_minor,
                   customer_remainder_minor, payment_status, settlement_status,
                   occurred_at, recorded_at
            FROM participation_transactions
            ORDER BY recorded_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def list_participation_adjustments(limit=200):
    with connection() as conn:
        return conn.execute(
            """
            SELECT id, provider, provider_transaction_id, transaction_id,
                   adjustment_type, amount_minor, currency, reason, occurred_at,
                   recorded_at
            FROM participation_transaction_adjustments
            ORDER BY recorded_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def update_participation_product_review(product_id, verification_status, provider_status, review_note=None):
    """Admin review only; agreement acceptance remains a separate customer action."""
    with connection() as conn:
        previous = conn.execute(
            """
            SELECT product_verification_status, provider_coverage_status
            FROM participation_products
            WHERE product_id = %s
            FOR UPDATE
            """,
            (product_id,),
        ).fetchone()
        if previous is None:
            return None
        updated = conn.execute(
            """
            UPDATE participation_products
            SET product_verification_status = %s,
                provider_coverage_status = %s,
                updated_at = NOW()
            WHERE product_id = %s
            RETURNING product_id, product_verification_status,
                      provider_coverage_status, agreement_status, updated_at
            """,
            (verification_status, provider_status, product_id),
        ).fetchone()
        conn.execute(
            """
            INSERT INTO participation_product_review_events (
                product_id, previous_verification_status, new_verification_status,
                previous_provider_status, new_provider_status, review_note
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                product_id, previous["product_verification_status"], verification_status,
                previous["provider_coverage_status"], provider_status, review_note,
            ),
        )
        return updated
