import hashlib
import os
from urllib.parse import urlsplit
import re
import threading
from datetime import datetime, timezone
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

import email_validation
import component_autoconnect

INQUIRY_RETENTION_DAYS = 365

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


def expected_clone_database_name() -> str:
    """Return the owner-configured exact database name; never infer it from a URL."""
    value = os.environ.get("GREENCO_CLONE_DATABASE_NAME", "").strip()
    return value if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,62}", value) else ""


def expected_clone_database_host() -> str:
    """Return the owner-configured exact database hostname; never infer it."""
    value = os.environ.get("GREENCO_CLONE_DATABASE_HOST", "").strip().lower().rstrip(".")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", value) or ".." in value:
        return ""
    return value


def database_url_host_matches(url: str) -> bool:
    """Check the configured URL host before opening any connection."""
    expected = expected_clone_database_host()
    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() not in {"postgres", "postgresql"}:
            return False
        actual = parsed.hostname
    except (TypeError, ValueError):
        return False
    return bool(expected and actual and actual.lower().rstrip(".") == expected)


def database_identity_matches(conn) -> bool:
    """Verify the connected PostgreSQL database against the owner-configured Clone name."""
    expected = expected_clone_database_name()
    if not expected:
        return False
    row = conn.execute("SELECT current_database() AS database_name").fetchone()
    actual = row.get("database_name") if isinstance(row, dict) else (row[0] if row else None)
    return isinstance(actual, str) and actual == expected


def database_writes_enabled() -> bool:
    """Permit database access only after Clone isolation and exact DB-name attestation."""
    return (
        os.environ.get("RENDER_SERVICE_ID", "").strip() == CLONE_SERVICE_ID
        and os.environ.get("GREENCO_CLONE_DB_ISOLATED", "").strip().lower() == "true"
        and bool(expected_clone_database_name())
        and bool(expected_clone_database_host())
    )


def protected_diagnostics_enabled() -> bool:
    """Permit narrowly scoped read-only diagnostics only on Clone with owner approval."""
    return (
        os.environ.get("RENDER_SERVICE_ID", "").strip() == CLONE_SERVICE_ID
        and os.environ.get("GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED", "").strip().lower() == "true"
    )

MATRIX_READ_TABLES = frozenset({
    # Core retrieval corpus
    ("public", "knowledge_sources"),
    ("public", "knowledge_documents"),
    ("public", "knowledge_chunks"),
    ("public", "knowledge_jurisdictions"),
    # Read-only Librarian catalog and maintenance views
    ("public", "knowledge_catalog_nodes"),
    ("public", "knowledge_catalog_aliases"),
    ("public", "knowledge_catalog_document_links"),
    ("public", "knowledge_file_registry"),
    ("public", "knowledge_maintenance_events"),
})


def matrix_read_only_url() -> str:
    """Return only the dedicated least-privilege Matrix reader URL."""
    return os.environ.get("GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL", "").strip()


def _matrix_reader_gates(url: str) -> bool:
    return (
        protected_diagnostics_enabled()
        and os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() == "true"
        and os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() == "true"
        and bool(expected_clone_database_name())
        and bool(expected_clone_database_host())
        and bool(url)
        and database_url_host_matches(url)
    )


def matrix_read_only_enabled() -> bool:
    """Require the core Matrix reader URL and owner-approved Clone gates."""
    return _matrix_reader_gates(matrix_read_only_url())


def matrix_archive_read_only_url() -> str:
    """Return the separate archive-reader URL; it has a distinct exact grant set."""
    return os.environ.get("GREENCO_CLONE_MATRIX_ARCHIVE_READONLY_DATABASE_URL", "").strip()


def matrix_archive_read_only_enabled() -> bool:
    """Require a distinct archive reader URL and the same Clone isolation gates."""
    archive_url = matrix_archive_read_only_url()
    core_url = matrix_read_only_url()
    return (
        bool(core_url and archive_url and archive_url != core_url)
        and archive_url != matrix_asset_rights_read_only_url()
        and os.environ.get("GREENCO_CLONE_MATRIX_ARCHIVE_ENABLED", "").strip().lower() == "true"
        and os.environ.get("GREENCO_CLONE_MATRIX_ARCHIVE_ISOLATED", "").strip().lower() == "true"
        and _matrix_reader_gates(archive_url)
    )


@contextmanager
def matrix_read_only_connection(*, allowed_tables=None, archive_reader=False, asset_rights_reader=False):
    """Open a dedicated read-only role with an exact table allowlist.

    Core, archive, and customer-asset readers use separate URLs and roles. Each
    role is checked against its exact table allowlist and must have no write,
    ownership, elevated-role, or schema-create privileges.
    """
    if sum(bool(v) for v in (archive_reader, asset_rights_reader)) > 1:
        raise ValueError("Select only one specialized Matrix reader.")
    if asset_rights_reader:
        if not matrix_asset_rights_read_only_enabled():
            raise RuntimeError("Dedicated Clone customer-asset rights reader is not configured.")
        url = matrix_asset_rights_read_only_url()
        default_tables = MATRIX_ASSET_RIGHTS_READ_TABLES
    elif archive_reader:
        if not matrix_archive_read_only_enabled():
            raise RuntimeError("Dedicated Clone Matrix archive reader is not configured.")
        url = matrix_archive_read_only_url()
        default_tables = MATRIX_ARCHIVE_READ_TABLES
    else:
        if not matrix_read_only_enabled():
            raise RuntimeError("Dedicated Clone Matrix read-only connection is not configured.")
        url = matrix_read_only_url()
        default_tables = MATRIX_READ_TABLES
    expected_tables = default_tables if allowed_tables is None else frozenset(allowed_tables)
    if not expected_tables or not expected_tables.issubset(default_tables):
        raise ValueError("Matrix reader table scope cannot exceed its fixed role allowlist.")
    with psycopg.connect(
        url,
        row_factory=dict_row,
        connect_timeout=5,
        options="-c default_transaction_read_only=on -c statement_timeout=5000 -c lock_timeout=1000",
    ) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION READ ONLY")
            if not database_identity_matches(conn):
                raise RuntimeError("Matrix reader is connected to an unexpected database identity.")
            role = conn.execute("""
                SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls
                FROM pg_roles WHERE rolname = current_user
            """).fetchone()
            if not role or any(bool(role.get(key)) for key in (
                "rolsuper", "rolcreatedb", "rolcreaterole", "rolreplication", "rolbypassrls"
            )):
                raise RuntimeError("Matrix reader role has prohibited PostgreSQL role privileges.")
            rows = conn.execute("""
                SELECT n.nspname AS schema_name, c.relname AS object_name,
                       c.relkind AS object_kind,
                       (c.relowner = (SELECT oid FROM pg_roles WHERE rolname = current_user)) AS is_owner,
                       CASE WHEN c.relkind = 'S'
                            THEN has_sequence_privilege(current_user, c.oid, 'SELECT')
                            ELSE has_table_privilege(current_user, c.oid, 'SELECT') END AS can_select,
                       CASE WHEN c.relkind = 'S'
                            THEN (has_sequence_privilege(current_user, c.oid, 'USAGE')
                                  OR has_sequence_privilege(current_user, c.oid, 'UPDATE'))
                            ELSE (has_table_privilege(current_user, c.oid, 'INSERT')
                                  OR has_table_privilege(current_user, c.oid, 'UPDATE')
                                  OR has_table_privilege(current_user, c.oid, 'DELETE')
                                  OR has_table_privilege(current_user, c.oid, 'TRUNCATE')
                                  OR has_table_privilege(current_user, c.oid, 'REFERENCES')
                                  OR has_table_privilege(current_user, c.oid, 'TRIGGER')) END AS can_write
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind IN ('r','p','v','m','f','S')
                  AND n.nspname NOT IN ('pg_catalog','information_schema')
                  AND n.nspname NOT LIKE 'pg_toast%'
            """).fetchall()
            schemas = conn.execute("""
                SELECT n.nspname AS schema_name,
                       has_schema_privilege(current_user, n.oid, 'CREATE') AS can_create
                FROM pg_namespace n
                WHERE n.nspname NOT IN ('pg_catalog','information_schema')
                  AND n.nspname NOT LIKE 'pg_toast%'
            """).fetchall()
            visible = {
                (row["schema_name"], row["object_name"])
                for row in rows if row.get("can_select")
            }
            owned = [row for row in rows if row.get("is_owner")]
            writable = [row for row in rows if row.get("can_write")]
            extra = visible - expected_tables
            missing = expected_tables - visible
            schema_create = [row["schema_name"] for row in schemas if row.get("can_create")]
            if owned or writable or extra or missing or schema_create:
                raise RuntimeError("Matrix reader privileges do not match the strict read-only table allowlist.")
            yield conn


MATRIX_ARCHIVE_READ_TABLES = MATRIX_READ_TABLES | frozenset({
    ("public", "knowledge_archives"),
    ("public", "knowledge_archive_members"),
})


@contextmanager
def matrix_archive_read_only_connection():
    """Open the archive reader with its own exact 11-table SELECT allowlist."""
    with matrix_read_only_connection(archive_reader=True) as conn:
        yield conn


MATRIX_ASSET_RIGHTS_READ_TABLES = frozenset({
    ("public", "customer_asset_identities"),
    ("public", "customer_asset_memberships"),
    ("public", "customer_asset_authorities"),
    ("public", "customer_created_assets"),
    ("public", "customer_asset_party_rights"),
    ("public", "customer_asset_versions"),
    ("public", "customer_asset_lineage"),
    ("public", "customer_asset_rights_evidence"),
    ("public", "customer_asset_rights_evidence_reviews"),
    ("public", "customer_asset_rights_events"),
    ("public", "customer_asset_export_receipts"),
})


def matrix_asset_rights_read_only_url() -> str:
    """Return the dedicated customer-asset reader URL, never the core Matrix URL."""
    return os.environ.get("GREENCO_CLONE_ASSET_RIGHTS_READONLY_DATABASE_URL", "").strip()


def matrix_asset_rights_read_only_enabled() -> bool:
    """Require an isolated, distinct, owner-approved customer-asset read role."""
    asset_url = matrix_asset_rights_read_only_url()
    core_url = matrix_read_only_url()
    archive_url = matrix_archive_read_only_url()
    return (
        _matrix_reader_gates(asset_url)
        and os.environ.get("GREENCO_CLONE_ASSET_RIGHTS_MATRIX_ENABLED", "").strip().lower() == "true"
        and os.environ.get("GREENCO_CLONE_ASSET_RIGHTS_MATRIX_ISOLATED", "").strip().lower() == "true"
        and asset_url != core_url
        and asset_url != archive_url
    )


@contextmanager
def matrix_asset_rights_read_only_connection():
    """Open the separate exact 11-table customer-asset rights reader."""
    with matrix_read_only_connection(asset_rights_reader=True) as conn:
        yield conn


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
        payment_provider VARCHAR(120) NOT NULL,
        platform_account_ref VARCHAR(180),
        platform_product_ref VARCHAR(180),
        platform_price_ref VARCHAR(180),
        transaction_currency VARCHAR(24) NOT NULL,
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
    "ALTER TABLE participation_enrollments ADD COLUMN IF NOT EXISTS transaction_currency VARCHAR(24)",
    "UPDATE participation_enrollments SET transaction_currency = payout_currency WHERE transaction_currency IS NULL",
    "ALTER TABLE participation_enrollments ALTER COLUMN transaction_currency SET NOT NULL",
    "ALTER TABLE participation_enrollments ADD COLUMN IF NOT EXISTS payment_provider VARCHAR(120)",
    "UPDATE participation_enrollments SET payment_provider = sales_platform WHERE payment_provider IS NULL",
    "ALTER TABLE participation_enrollments ALTER COLUMN payment_provider SET NOT NULL",
    "ALTER TABLE participation_enrollments ADD COLUMN IF NOT EXISTS platform_product_ref VARCHAR(180)",
    "ALTER TABLE participation_enrollments ADD COLUMN IF NOT EXISTS platform_price_ref VARCHAR(180)",
    """
    CREATE TABLE IF NOT EXISTS participation_products (
        product_id VARCHAR(80) PRIMARY KEY,
        enrollment_id BIGINT NOT NULL REFERENCES participation_enrollments(id) ON DELETE RESTRICT,
        product_name VARCHAR(180) NOT NULL,
        product_url TEXT,
        country VARCHAR(100) NOT NULL,
        sales_platform VARCHAR(120) NOT NULL,
        payment_provider VARCHAR(120) NOT NULL,
        platform_account_ref VARCHAR(180),
        platform_product_ref VARCHAR(180),
        platform_price_ref VARCHAR(180),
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
    "ALTER TABLE participation_products ADD COLUMN IF NOT EXISTS payment_provider VARCHAR(120)",
    "UPDATE participation_products SET payment_provider = sales_platform WHERE payment_provider IS NULL",
    "ALTER TABLE participation_products ALTER COLUMN payment_provider SET NOT NULL",
    "ALTER TABLE participation_products ADD COLUMN IF NOT EXISTS platform_product_ref VARCHAR(180)",
    "ALTER TABLE participation_products ADD COLUMN IF NOT EXISTS platform_price_ref VARCHAR(180)",
    """
    INSERT INTO participation_products (
        product_id, enrollment_id, product_name, product_url, country,
        sales_platform, payment_provider, platform_account_ref, platform_product_ref,
        platform_price_ref, transaction_currency
    )
    SELECT product_id, id, product_name, product_url, country_code,
           sales_platform, COALESCE(payment_provider, sales_platform), platform_account_ref, platform_product_ref,
           platform_price_ref, transaction_currency
    FROM participation_enrollments
    ON CONFLICT (product_id) DO NOTHING
    """,
    "CREATE INDEX IF NOT EXISTS participation_products_provider_product_idx ON participation_products (sales_platform, platform_product_ref)",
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
    CREATE TABLE IF NOT EXISTS participation_provider_mapping_events (
        id BIGSERIAL PRIMARY KEY,
        product_id VARCHAR(80) NOT NULL REFERENCES participation_products(product_id) ON DELETE RESTRICT,
        previous_account_ref VARCHAR(180),
        new_account_ref VARCHAR(180) NOT NULL,
        previous_product_ref VARCHAR(180),
        new_product_ref VARCHAR(180) NOT NULL,
        previous_price_ref VARCHAR(180),
        new_price_ref VARCHAR(180),
        review_note TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_provider_mapping_events_idx ON participation_provider_mapping_events (product_id, created_at DESC)",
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
        accepted_by_email VARCHAR(180),
        acceptance_method VARCHAR(80),
        acceptance_evidence_ref VARCHAR(240),
        acceptance_recorded_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (product_id, version)
    )
    """,
    "ALTER TABLE participation_agreements ADD COLUMN IF NOT EXISTS accepted_by_email VARCHAR(180)",
    "ALTER TABLE participation_agreements ADD COLUMN IF NOT EXISTS acceptance_method VARCHAR(80)",
    "ALTER TABLE participation_agreements ADD COLUMN IF NOT EXISTS acceptance_evidence_ref VARCHAR(240)",
    "ALTER TABLE participation_agreements ADD COLUMN IF NOT EXISTS acceptance_recorded_at TIMESTAMPTZ",
    """
    CREATE TABLE IF NOT EXISTS participation_agreement_events (
        id BIGSERIAL PRIMARY KEY,
        agreement_id BIGINT NOT NULL REFERENCES participation_agreements(id) ON DELETE RESTRICT,
        product_id VARCHAR(80) NOT NULL REFERENCES participation_products(product_id) ON DELETE RESTRICT,
        event_type VARCHAR(48) NOT NULL,
        actor_label VARCHAR(120) NOT NULL,
        note TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_agreement_events_idx ON participation_agreement_events (agreement_id, created_at DESC)",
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
        currency_exponent SMALLINT NOT NULL CHECK (currency_exponent BETWEEN 0 AND 18),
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
            CHECK (adjustment_type IN ('refund', 'chargeback', 'dispute', 'correction')),
        amount_minor BIGINT NOT NULL CHECK (amount_minor >= 0),
        greenco_share_reversal_minor BIGINT NOT NULL CHECK (greenco_share_reversal_minor >= 0),
        customer_reversal_minor BIGINT NOT NULL CHECK (customer_reversal_minor >= 0),
        currency VARCHAR(24) NOT NULL,
        currency_exponent SMALLINT NOT NULL CHECK (currency_exponent BETWEEN 0 AND 18),
        reason TEXT,
        provider_event_verified BOOLEAN NOT NULL DEFAULT TRUE CHECK (provider_event_verified = TRUE),
        occurred_at TIMESTAMPTZ,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (provider, provider_event_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS participation_adjustments_transaction_idx ON participation_transaction_adjustments (transaction_id, recorded_at DESC)",
    "ALTER TABLE participation_transaction_adjustments ADD COLUMN IF NOT EXISTS greenco_share_reversal_minor BIGINT NOT NULL DEFAULT 0",
    "ALTER TABLE participation_transaction_adjustments ADD COLUMN IF NOT EXISTS customer_reversal_minor BIGINT NOT NULL DEFAULT 0",
    "ALTER TABLE participation_transactions ADD COLUMN IF NOT EXISTS currency_exponent SMALLINT NOT NULL DEFAULT 2 CHECK (currency_exponent BETWEEN 0 AND 18)",
    "ALTER TABLE participation_transaction_adjustments ADD COLUMN IF NOT EXISTS currency_exponent SMALLINT NOT NULL DEFAULT 2 CHECK (currency_exponent BETWEEN 0 AND 18)",
    """
    CREATE TABLE IF NOT EXISTS ip_clearance_cases (
        product_id VARCHAR(80) PRIMARY KEY,
        product_name VARCHAR(180) NOT NULL,
        creator_reference VARCHAR(180),
        protection_route VARCHAR(32) NOT NULL DEFAULT 'pending'
            CHECK (protection_route IN ('pending','patent_application','patent_assignment','patent_license','trade_secret','copyright_design','other','no_patent_route')),
        patent_search_status VARCHAR(24) NOT NULL DEFAULT 'pending'
            CHECK (patent_search_status IN ('pending','in_progress','completed')),
        protection_package_presented BOOLEAN NOT NULL DEFAULT FALSE,
        rights_status VARCHAR(32) NOT NULL DEFAULT 'pending'
            CHECK (rights_status IN ('pending','filed','acquired','licensed','counsel_no_patent_route')),
        rights_evidence_ref TEXT,
        jurisdictions TEXT,
        ownership_verified BOOLEAN NOT NULL DEFAULT FALSE,
        confidentiality_reviewed BOOLEAN NOT NULL DEFAULT FALSE,
        public_disclosure_reviewed BOOLEAN NOT NULL DEFAULT FALSE,
        freedom_to_operate_status VARCHAR(24) NOT NULL DEFAULT 'pending'
            CHECK (freedom_to_operate_status IN ('pending','reviewed','concerns','blocked')),
        counsel_review_ref TEXT,
        implementation_verified BOOLEAN NOT NULL DEFAULT FALSE,
        independent_review_status VARCHAR(24) NOT NULL DEFAULT 'pending'
            CHECK (independent_review_status IN ('pending','blocked','passed')),
        independent_review_ref TEXT,
        independent_review_summary TEXT,
        independent_review_sources TEXT NOT NULL DEFAULT '[]',
        owner_approval BOOLEAN NOT NULL DEFAULT FALSE,
        decision_status VARCHAR(24) NOT NULL DEFAULT 'blocked'
            CHECK (decision_status IN ('blocked','cleared')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS ip_clearance_events (
        id BIGSERIAL PRIMARY KEY,
        product_id VARCHAR(80) NOT NULL REFERENCES ip_clearance_cases(product_id) ON DELETE RESTRICT,
        actor_type VARCHAR(24) NOT NULL CHECK (actor_type IN ('administrator','independent_guard')),
        event_type VARCHAR(48) NOT NULL,
        decision_status VARCHAR(24) NOT NULL,
        details JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS ip_clearance_events_product_idx ON ip_clearance_events (product_id, created_at DESC)",
    "ALTER TABLE ip_clearance_cases ADD COLUMN IF NOT EXISTS independent_review_summary TEXT",
    "ALTER TABLE ip_clearance_cases ADD COLUMN IF NOT EXISTS independent_review_sources TEXT NOT NULL DEFAULT '[]'",
    """
    CREATE TABLE IF NOT EXISTS program_artifacts (
        artifact_id VARCHAR(36) PRIMARY KEY,
        owner_email VARCHAR(180) NOT NULL,
        title VARCHAR(160) NOT NULL,
        language VARCHAR(24) NOT NULL,
        filename VARCHAR(180) NOT NULL,
        source_text TEXT NOT NULL,
        source_sha256 CHAR(64) NOT NULL,
        data_sensitivity VARCHAR(24) NOT NULL DEFAULT 'unknown'
            CHECK (data_sensitivity IN ('public','internal','confidential','regulated','unknown')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        expires_at TIMESTAMPTZ NOT NULL DEFAULT NOW() + INTERVAL '30 days'
    )
    """,
    "ALTER TABLE program_artifacts ADD COLUMN IF NOT EXISTS data_sensitivity VARCHAR(24) NOT NULL DEFAULT 'unknown' CHECK (data_sensitivity IN ('public','internal','confidential','regulated','unknown'))",
    "CREATE INDEX IF NOT EXISTS program_artifacts_owner_created_idx ON program_artifacts (owner_email, created_at DESC)",
    "CREATE INDEX IF NOT EXISTS program_artifacts_expiry_idx ON program_artifacts (expires_at)",
    """
    CREATE TABLE IF NOT EXISTS program_sandbox_runs (
        run_id VARCHAR(36) PRIMARY KEY,
        owner_email VARCHAR(180) NOT NULL,
        artifact_id VARCHAR(36) NOT NULL,
        sandbox_id VARCHAR(128),
        status VARCHAR(32) NOT NULL DEFAULT 'requested',
        exit_code INTEGER,
        output_text TEXT NOT NULL DEFAULT '',
        error_message VARCHAR(500) NOT NULL DEFAULT '',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        completed_at TIMESTAMPTZ
    )
    """,
    "CREATE INDEX IF NOT EXISTS program_sandbox_runs_owner_created_idx ON program_sandbox_runs (owner_email, created_at DESC)",
    "CREATE INDEX IF NOT EXISTS program_sandbox_runs_status_updated_idx ON program_sandbox_runs (status, updated_at)",
    """
    CREATE TABLE IF NOT EXISTS agent_learning_signals (
        signal_id VARCHAR(32) PRIMARY KEY,
        domain VARCHAR(40) NOT NULL,
        outcome VARCHAR(16) NOT NULL CHECK (outcome IN ('completed','partial','blocked','failed')),
        issue VARCHAR(400) NOT NULL,
        lesson VARCHAR(400) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS agent_learning_domain_created_idx ON agent_learning_signals (domain, created_at DESC)",
    """
    CREATE TABLE IF NOT EXISTS agent_evolution_proposals (
        proposal_id VARCHAR(32) PRIMARY KEY,
        title VARCHAR(140) NOT NULL,
        domain VARCHAR(40) NOT NULL,
        rationale VARCHAR(800) NOT NULL,
        proposed_change VARCHAR(1200) NOT NULL,
        protected_areas JSONB NOT NULL DEFAULT '[]'::jsonb,
        blocked_areas JSONB NOT NULL DEFAULT '[]'::jsonb,
        status VARCHAR(40) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        reviewed_at TIMESTAMPTZ,
        execution_authorized BOOLEAN NOT NULL DEFAULT FALSE,
        deployment_authorized BOOLEAN NOT NULL DEFAULT FALSE
    )
    """,
    "CREATE INDEX IF NOT EXISTS agent_evolution_proposals_created_idx ON agent_evolution_proposals (created_at DESC)",
    """
    CREATE TABLE IF NOT EXISTS concierge_tasks (
        task_id VARCHAR(32) PRIMARY KEY,
        member_id VARCHAR(128) NOT NULL,
        title VARCHAR(160) NOT NULL,
        details VARCHAR(2000) NOT NULL DEFAULT '',
        priority VARCHAR(12) NOT NULL DEFAULT 'normal' CHECK (priority IN ('low','normal','high')),
        status VARCHAR(16) NOT NULL DEFAULT 'open'
            CHECK (status IN ('open','in_progress','blocked','completed','cancelled')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS concierge_tasks_member_created_idx ON concierge_tasks (member_id, created_at DESC)",
    """
    CREATE TABLE IF NOT EXISTS concierge_intelligence_packages (
        package_id UUID PRIMARY KEY,
        task VARCHAR(240) NOT NULL,
        scope VARCHAR(120) NOT NULL,
        status VARCHAR(40) NOT NULL,
        integrity_sha256 CHAR(64) NOT NULL,
        package JSONB NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS concierge_intelligence_packages_created_idx ON concierge_intelligence_packages (created_at DESC)",
    """
    CREATE TABLE IF NOT EXISTS concierge_coordinator_nodes (
        coordinator_id UUID PRIMARY KEY,
        parent_id UUID REFERENCES concierge_coordinator_nodes(coordinator_id),
        display_name VARCHAR(120) NOT NULL,
        domain VARCHAR(40) NOT NULL,
        status VARCHAR(24) NOT NULL DEFAULT 'active'
            CHECK (status IN ('active','degraded','paused','retired')),
        runtime_mode VARCHAR(32) NOT NULL DEFAULT 'logical_shared_process',
        generation INTEGER NOT NULL DEFAULT 0 CHECK (generation >= 0),
        tested_capacity INTEGER NOT NULL DEFAULT 1 CHECK (tested_capacity >= 1),
        active_workloads INTEGER NOT NULL DEFAULT 0 CHECK (active_workloads >= 0),
        reported_active_workloads INTEGER NOT NULL DEFAULT 0 CHECK (reported_active_workloads >= 0),
        queued_workloads INTEGER NOT NULL DEFAULT 0 CHECK (queued_workloads >= 0),
        p95_latency_ms INTEGER NOT NULL DEFAULT 0 CHECK (p95_latency_ms >= 0),
        success_rate DOUBLE PRECISION NOT NULL DEFAULT 1.0 CHECK (success_rate BETWEEN 0 AND 1),
        quality_score DOUBLE PRECISION NOT NULL DEFAULT 1.0 CHECK (quality_score BETWEEN 0 AND 1),
        error_rate DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (error_rate BETWEEN 0 AND 1),
        assigned_scopes JSONB NOT NULL DEFAULT '[]'::jsonb,
        created_by VARCHAR(40) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS concierge_coordinator_nodes_parent_idx ON concierge_coordinator_nodes (parent_id, status)",
    """
    CREATE TABLE IF NOT EXISTS concierge_coordinator_scale_requests (
        request_id UUID PRIMARY KEY,
        requested_by VARCHAR(40) NOT NULL,
        domain VARCHAR(40) NOT NULL,
        reason VARCHAR(1000) NOT NULL,
        status VARCHAR(24) NOT NULL DEFAULT 'accepted'
            CHECK (status IN ('accepted','created','rejected','deferred')),
        coordinator_id UUID REFERENCES concierge_coordinator_nodes(coordinator_id),
        request_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS concierge_coordinator_scale_requests_created_idx ON concierge_coordinator_scale_requests (created_at DESC)",
    """
    CREATE TABLE IF NOT EXISTS concierge_coordinator_workload_reservations (
        reservation_id UUID PRIMARY KEY,
        coordinator_id UUID NOT NULL REFERENCES concierge_coordinator_nodes(coordinator_id),
        workload_domain VARCHAR(40) NOT NULL,
        workload_scope VARCHAR(120),
        status VARCHAR(16) NOT NULL DEFAULT 'active'
            CHECK (status IN ('active','released','expired')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        completed_at TIMESTAMPTZ
    )
    """,
    "CREATE INDEX IF NOT EXISTS concierge_coordinator_reservations_active_idx ON concierge_coordinator_workload_reservations (coordinator_id, status)",
)


def database_url():
    return os.environ.get("DATABASE_URL", "").strip()


@contextmanager
def connection():
    if not database_writes_enabled():
        raise RuntimeError("Clone database access is disabled until database identity and scope isolation are verified.")
    url = database_url()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    if not database_url_host_matches(url):
        raise RuntimeError("Configured database host does not match the owner-verified Clone database host.")
    with component_autoconnect.database_connection(url) as conn:
        if not database_identity_matches(conn):
            raise RuntimeError("Connected database does not match the owner-configured Clone database identity.")
        yield conn


@contextmanager
def read_only_connection():
    """Open a bounded diagnostic-only read session after explicit owner approval."""
    if not protected_diagnostics_enabled():
        raise RuntimeError("Protected database diagnostics require Clone service identity and owner approval.")
    url = database_url()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    if not database_url_host_matches(url):
        raise RuntimeError("Configured database host does not match the owner-verified Clone database host.")
    with psycopg.connect(
        url,
        row_factory=dict_row,
        connect_timeout=5,
        options="-c default_transaction_read_only=on -c statement_timeout=3000 -c lock_timeout=1000",
    ) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION READ ONLY")
            if not database_identity_matches(conn):
                raise RuntimeError("Connected database does not match the owner-configured Clone database identity.")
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



def store_coordination_package(package):
    """Persist a validated coordinator packet without executing its contents."""
    import json
    with connection() as conn:
        row = conn.execute(
            """
            INSERT INTO concierge_intelligence_packages (
                package_id, task, scope, status, integrity_sha256, package
            ) VALUES (%s, %s, %s, %s, %s, %s::jsonb)
            RETURNING package_id, task, scope, status, integrity_sha256, created_at
            """,
            (
                package["package_id"], package["task"], package["scope"],
                package["status"], package["integrity_sha256"],
                json.dumps(package),
            ),
        ).fetchone()
        return row


def list_coordination_packages(limit=25):
    import json
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("limit must be an integer")
    limit = max(1, min(100, limit))
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT package FROM concierge_intelligence_packages
            ORDER BY created_at DESC LIMIT %s
            """,
            (limit,),
        ).fetchall()
        return [row["package"] if isinstance(row["package"], dict) else json.loads(row["package"]) for row in rows]


def get_coordination_package(package_id):
    import json
    with connection() as conn:
        row = conn.execute(
            "SELECT package FROM concierge_intelligence_packages WHERE package_id = %s",
            (package_id,),
        ).fetchone()
        if row is None:
            return None
        return row["package"] if isinstance(row["package"], dict) else json.loads(row["package"])


def create_coordinator_node(node):
    """Create a logical coordinator in the shared matrix; no cloud service is provisioned."""
    import json
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO concierge_coordinator_nodes (
                coordinator_id, parent_id, display_name, domain, status, runtime_mode,
                generation, tested_capacity, assigned_scopes, created_by
            ) VALUES (%s, %s, %s, %s, %s, 'logical_shared_process', %s, %s, %s::jsonb, %s)
            RETURNING *
            """,
            (node["coordinator_id"], node.get("parent_id"), node["display_name"], node["domain"],
             node.get("status", "active"), node["generation"], node["tested_capacity"],
             json.dumps(node["assigned_scopes"]), node["created_by"]),
        ).fetchone()


def list_coordinator_nodes():
    import json
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM concierge_coordinator_nodes ORDER BY generation, created_at"
        ).fetchall()
        return [dict(row) for row in rows]


def update_coordinator_metrics(coordinator_id, metrics, remote_authenticated=False):
    import json
    with connection() as conn:
        return conn.execute(
            """
            UPDATE concierge_coordinator_nodes
            SET tested_capacity = %s, reported_active_workloads = %s, queued_workloads = %s,
                p95_latency_ms = %s, success_rate = %s, quality_score = %s,
                error_rate = %s, status = CASE WHEN status = 'paused' THEN 'paused' ELSE %s END,
                runtime_mode = CASE WHEN %s THEN 'remote_connected' ELSE runtime_mode END,
                updated_at = NOW()
            WHERE coordinator_id = %s
            RETURNING *
            """,
            (metrics["tested_capacity"], metrics["active_workloads"], metrics["queued_workloads"],
             metrics["p95_latency_ms"], metrics["success_rate"], metrics["quality_score"],
             metrics["error_rate"], metrics["status"], remote_authenticated, coordinator_id),
        ).fetchone()


def commit_coordinator_node(coordinator_id, metrics):
    """Activate a paused candidate only after the master-level validation gate."""
    with connection() as conn:
        return conn.execute(
            """
            UPDATE concierge_coordinator_nodes
            SET tested_capacity=%s, reported_active_workloads=0, queued_workloads=0,
                p95_latency_ms=%s, success_rate=%s, quality_score=%s, error_rate=%s,
                status='active', updated_at=NOW()
            WHERE coordinator_id=%s AND status='paused' AND parent_id IS NOT NULL
            RETURNING *
            """,
            (metrics["tested_capacity"], metrics["p95_latency_ms"], metrics["success_rate"],
             metrics["quality_score"], metrics["error_rate"], coordinator_id),
        ).fetchone()


def reserve_coordinator_workload(coordinator_id, domain, scope=None):
    """Atomically reserve one verified capacity slot and return its unique lease."""
    with connection() as conn:
        row = conn.execute(
            """
            UPDATE concierge_coordinator_nodes
            SET active_workloads = active_workloads + 1, updated_at = NOW()
            WHERE coordinator_id = %s AND status = 'active'
              AND active_workloads < LEAST(
                  tested_capacity,
                  COALESCE((SELECT max_active_workloads FROM concierge_coordinator_governance
                            WHERE concierge_coordinator_governance.coordinator_id = concierge_coordinator_nodes.coordinator_id),
                           tested_capacity)
              )
            RETURNING coordinator_id
            """,
            (coordinator_id,),
        ).fetchone()
        if row is None:
            return None
        import uuid
        return conn.execute(
            """
            INSERT INTO concierge_coordinator_workload_reservations (
                reservation_id, coordinator_id, workload_domain, workload_scope
            ) VALUES (%s, %s, %s, %s)
            RETURNING reservation_id, coordinator_id, workload_domain, workload_scope, status, created_at
            """,
            (str(uuid.uuid4()), coordinator_id, domain, scope),
        ).fetchone()


def release_coordinator_workload(reservation_id):
    """Release a lease exactly once; repeated completion calls are harmless."""
    with connection() as conn:
        row = conn.execute(
            """
            UPDATE concierge_coordinator_workload_reservations
            SET status = 'released', completed_at = NOW()
            WHERE reservation_id = %s AND status = 'active'
            RETURNING coordinator_id
            """,
            (reservation_id,),
        ).fetchone()
        if row is None:
            return None
        return conn.execute(
            """
            UPDATE concierge_coordinator_nodes
            SET active_workloads = GREATEST(0, active_workloads - 1), updated_at = NOW()
            WHERE coordinator_id = %s
            RETURNING coordinator_id, active_workloads, tested_capacity
            """,
            (row["coordinator_id"],),
        ).fetchone()


def create_coordinator_scale_request(request):
    import json
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO concierge_coordinator_scale_requests (
                request_id, requested_by, domain, reason, status, request_payload
            ) VALUES (%s, %s, %s, %s, 'accepted', %s::jsonb)
            RETURNING *
            """,
            (request["request_id"], request["requested_by"], request["domain"],
             request["reason"], json.dumps(request["request_payload"])),
        ).fetchone()


def complete_coordinator_scale_request(request_id, coordinator_id):
    with connection() as conn:
        return conn.execute(
            """
            UPDATE concierge_coordinator_scale_requests
            SET status = 'created', coordinator_id = %s
            WHERE request_id = %s AND status = 'accepted'
            RETURNING *
            """,
            (coordinator_id, request_id),
        ).fetchone()


def list_coordinator_scale_requests(limit=50):
    limit = max(1, min(int(limit), 200))
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM concierge_coordinator_scale_requests ORDER BY created_at DESC LIMIT %s",
            (limit,),
        ).fetchall()


def initialize():
    if not database_writes_enabled():
        return False
    with connection() as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(statement)
        # Enforce the approved retention window whenever the inquiry store is accessed.
        conn.execute(
            "DELETE FROM inquiries WHERE created_at < NOW() - (%s * INTERVAL '1 day')",
            (INQUIRY_RETENTION_DAYS,),
        )
        conn.execute("DELETE FROM program_artifacts WHERE expires_at <= NOW()")
    return True


_INITIALIZE_LOCK = threading.Lock()
_INITIALIZED_DATABASE_URL = None
_INITIALIZE_ADVISORY_KEY = 741092812


def initialize_once():
    """Run base-schema DDL only after explicit Clone DB isolation approval."""
    global _INITIALIZED_DATABASE_URL
    if not database_writes_enabled():
        return False
    current_url = database_url()
    if not current_url:
        raise RuntimeError("DATABASE_URL is not configured")
    if _INITIALIZED_DATABASE_URL == current_url:
        return
    with _INITIALIZE_LOCK:
        if _INITIALIZED_DATABASE_URL == current_url:
            return
        with connection() as lock_conn:
            lock_conn.execute("SELECT pg_advisory_lock(%s)", (_INITIALIZE_ADVISORY_KEY,))
            try:
                initialize()
            finally:
                lock_conn.execute("SELECT pg_advisory_unlock(%s)", (_INITIALIZE_ADVISORY_KEY,))
        _INITIALIZED_DATABASE_URL = current_url
    return True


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
                product_id, product_name, product_url, sales_platform, payment_provider,
                platform_account_ref, platform_product_ref, platform_price_ref,
                transaction_currency, payout_currency, disclosure_version,
                disclosure_acknowledged, setup_only_acknowledged
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            RETURNING id, enrollment_ref, status, created_at
            """,
            (
                data["enrollment_ref"], data["full_name"], data["email"],
                data["business_name"], data["country_code"], data["product_id"],
                data["product_name"], data["product_url"], data["sales_platform"],
                data["payment_provider"], data["platform_account_ref"], data["platform_product_ref"],
                data["platform_price_ref"], data["transaction_currency"],
                data["payout_currency"], data["disclosure_version"], data["disclosure_acknowledged"],
                data["setup_only_acknowledged"],
            ),
        ).fetchone()
        conn.execute(
            """
            INSERT INTO participation_products (
                product_id, enrollment_id, product_name, product_url, country,
                sales_platform, payment_provider, platform_account_ref, platform_product_ref,
                platform_price_ref, transaction_currency
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                data["product_id"], enrollment["id"], data["product_name"],
                data["product_url"], data["country_code"], data["sales_platform"],
                data["payment_provider"], data["platform_account_ref"], data["platform_product_ref"],
                data["platform_price_ref"], data["transaction_currency"],
            ),
        )
        return enrollment

def list_participation_enrollments(limit=100):
    with connection() as conn:
        return conn.execute(
            """
            SELECT id, enrollment_ref, full_name, email, business_name,
                   country_code, product_id, product_name, product_url,
                   sales_platform, payment_provider, platform_account_ref, platform_product_ref,
                   platform_price_ref, transaction_currency, payout_currency,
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
            SELECT p.product_id, p.product_name, p.country, p.sales_platform, p.payment_provider,
                   p.transaction_currency, p.platform_account_ref, p.platform_product_ref, p.platform_price_ref,
                   p.product_verification_status,
                   p.provider_coverage_status, p.agreement_status,
                   p.participation_rate_bps, p.created_at, e.full_name, e.email, e.payout_currency AS preferred_payout_currency,
                   e.enrollment_ref, review.review_note AS latest_review_note,
                   review.created_at AS latest_review_at,
                   mapping.review_note AS latest_mapping_note,
                   mapping.created_at AS latest_mapping_at
            FROM participation_products p
            JOIN participation_enrollments e ON e.id = p.enrollment_id
            LEFT JOIN LATERAL (
                SELECT review_note, created_at
                FROM participation_product_review_events
                WHERE product_id = p.product_id
                ORDER BY created_at DESC
                LIMIT 1
            ) review ON TRUE
            LEFT JOIN LATERAL (
                SELECT review_note, created_at
                FROM participation_provider_mapping_events
                WHERE product_id = p.product_id
                ORDER BY created_at DESC
                LIMIT 1
            ) mapping ON TRUE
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
                   currency_exponent, gross_amount_minor, sales_tax_minor, refunded_ex_tax_minor,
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
                   adjustment_type, amount_minor, greenco_share_reversal_minor,
                   customer_reversal_minor, currency, currency_exponent, reason, occurred_at,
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



def update_participation_provider_mapping(product_id, account_ref, provider_product_ref, price_ref=None, review_note=None):
    """Update non-secret provider catalog identifiers and preserve a mapping audit event."""
    account_ref = str(account_ref or "").strip()
    provider_product_ref = str(provider_product_ref or "").strip()
    price_ref = str(price_ref or "").strip() or None
    if not account_ref or not provider_product_ref:
        raise ValueError("Provider merchant/account and product references are required")
    if len(account_ref) > 180 or len(provider_product_ref) > 180 or (price_ref and len(price_ref) > 180):
        raise ValueError("Provider mapping reference is too long")
    with connection() as conn:
        previous = conn.execute(
            """
            SELECT platform_account_ref, platform_product_ref, platform_price_ref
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
            SET platform_account_ref = %s, platform_product_ref = %s,
                platform_price_ref = %s, updated_at = NOW()
            WHERE product_id = %s
            RETURNING product_id, platform_account_ref, platform_product_ref,
                      platform_price_ref, updated_at
            """,
            (account_ref, provider_product_ref, price_ref, product_id),
        ).fetchone()
        conn.execute(
            """
            INSERT INTO participation_provider_mapping_events (
                product_id, previous_account_ref, new_account_ref,
                previous_product_ref, new_product_ref,
                previous_price_ref, new_price_ref, review_note
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                product_id, previous["platform_account_ref"], account_ref,
                previous["platform_product_ref"], provider_product_ref,
                previous["platform_price_ref"], price_ref, review_note,
            ),
        )
        return updated



def _parse_agreement_timestamp(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(field_name + " must be an ISO-8601 timestamp with a timezone")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(field_name + " must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(field_name + " must include a timezone")
    return parsed.astimezone(timezone.utc)


def record_external_participation_agreement(data):
    """Record administrator-verified evidence of a separately signed, final product agreement."""
    product_id = str(data.get("product_id", "")).strip()
    version = str(data.get("version", "")).strip()
    terms_hash = str(data.get("terms_sha256", "")).strip().lower()
    accepted_email = str(data.get("accepted_by_email", "")).strip().lower()
    method = str(data.get("acceptance_method", "")).strip()
    evidence_ref = str(data.get("acceptance_evidence_ref", "")).strip()
    if not product_id or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}", product_id):
        raise ValueError("A valid GreenCo product ID is required")
    if not version or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", version):
        raise ValueError("A valid agreement version is required")
    if not re.fullmatch(r"[a-f0-9]{64}", terms_hash):
        raise ValueError("The final agreement SHA-256 must be 64 hexadecimal characters")
    if not email_validation.is_valid_email(accepted_email):
        raise ValueError("A valid accepting customer email is required")
    if not method or len(method) > 80 or not evidence_ref or len(evidence_ref) > 240:
        raise ValueError("An external signature method and evidence reference are required")
    accepted_at = _parse_agreement_timestamp(data.get("accepted_at"), "Accepted timestamp")
    effective_at = _parse_agreement_timestamp(data.get("effective_at"), "Effective timestamp")
    expires_at = _parse_agreement_timestamp(data["expires_at"], "Expiry timestamp") if data.get("expires_at") else None
    if accepted_at > datetime.now(timezone.utc):
        raise ValueError("Accepted timestamp cannot be in the future")
    if effective_at < accepted_at:
        raise ValueError("Effective timestamp cannot precede acceptance")
    if expires_at is not None and expires_at <= effective_at:
        raise ValueError("Expiry timestamp must be later than the effective timestamp")
    note = str(data.get("review_note", "")).strip()[:1000] or None
    with connection() as conn:
        product = conn.execute(
            """
            SELECT p.product_id, p.product_verification_status,
                   p.provider_coverage_status, p.platform_account_ref,
                   p.platform_product_ref, e.email
            FROM participation_products p
            JOIN participation_enrollments e ON e.id = p.enrollment_id
            WHERE p.product_id = %s
            FOR UPDATE OF p
            """,
            (product_id,),
        ).fetchone()
        if product is None:
            raise ValueError("Registered product was not found")
        if product["email"].strip().lower() != accepted_email:
            raise ValueError("Accepting email must match the registered customer")
        if product["product_verification_status"] != "verified":
            raise ValueError("Product ownership must be verified before agreement acceptance is recorded")
        if product["provider_coverage_status"] != "supported":
            raise ValueError("Provider, country and currency coverage must be supported before agreement acceptance")
        if not product["platform_account_ref"] or not product["platform_product_ref"]:
            raise ValueError("Verified provider merchant and product mappings are required")
        agreement = conn.execute(
            """
            INSERT INTO participation_agreements (
                agreement_ref, product_id, version, terms_sha256, status,
                accepted_at, effective_at, expires_at, accepted_by_email,
                acceptance_method, acceptance_evidence_ref, acceptance_recorded_at
            ) VALUES (%s, %s, %s, %s, 'accepted', %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (product_id, version) DO NOTHING
            RETURNING id, agreement_ref, product_id, version, terms_sha256,
                      status, accepted_at, effective_at, expires_at,
                      accepted_by_email, acceptance_method, acceptance_evidence_ref
            """,
            (
                data["agreement_ref"], product_id, version, terms_hash,
                accepted_at, effective_at, expires_at, accepted_email,
                method, evidence_ref,
            ),
        ).fetchone()
        if agreement is None:
            raise ValueError("An agreement with this product ID and version is already recorded")
        conn.execute(
            "UPDATE participation_products SET agreement_status = 'accepted', updated_at = NOW() WHERE product_id = %s",
            (product_id,),
        )
        conn.execute(
            """
            INSERT INTO participation_agreement_events (
                agreement_id, product_id, event_type, actor_label, note
            ) VALUES (%s, %s, 'external_acceptance_recorded', 'administrator', %s)
            """,
            (agreement["id"], product_id, note),
        )
        return agreement


def list_participation_agreements(limit=200):
    with connection() as conn:
        return conn.execute(
            """
            SELECT a.agreement_ref, a.product_id, p.product_name, a.version,
                   a.terms_sha256, a.status, a.accepted_at, a.effective_at,
                   a.expires_at, a.accepted_by_email, a.acceptance_method,
                   a.acceptance_evidence_ref, a.acceptance_recorded_at
            FROM participation_agreements a
            JOIN participation_products p ON p.product_id = a.product_id
            ORDER BY a.created_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()


def record_verified_participation_transaction(data):
    """Append a paid transaction only after a provider-specific adapter verifies its signed event."""
    from revenue_share import calculate_product_participation

    if data.get("provider_event_verified") is not True:
        raise ValueError("Provider event signature must be verified before ledger insertion")
    if data.get("payment_status") not in {"paid", "captured"}:
        raise ValueError("Only successfully paid or captured transactions qualify")
    provider = str(data["provider"]).strip().lower()
    currency = str(data["currency"]).strip().upper()
    if not provider or not currency or "gross_amount_minor" not in data:
        raise ValueError("Provider, currency and gross amount are required")
    for key in ("gross_amount_minor", "sales_tax_minor", "refunded_ex_tax_minor"):
        value = data.get(key, 0)
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError("Transaction amounts must be integer minor units")
    for key in ("provider_event_id", "provider_transaction_id", "product_id"):
        if not str(data.get(key, "")).strip():
            raise ValueError("Provider event, transaction and product references are required")
    if not str(data.get("provider_account_ref", "")).strip() or not str(data.get("provider_product_ref", "")).strip():
        raise ValueError("A verified provider account and product mapping are required")
    exponent = data.get("currency_exponent")
    if not isinstance(exponent, int) or isinstance(exponent, bool) or not 0 <= exponent <= 18:
        raise ValueError("Provider currency exponent must be supplied as an integer from 0 to 18")
    event_type = str(data.get("event_type", "payment")).strip()
    if not event_type:
        raise ValueError("Provider event type is required")
    occurred_at = data.get("occurred_at")
    with connection() as conn:
        eligible = conn.execute(
            """
            SELECT p.transaction_currency, p.participation_rate_bps,
                   p.product_verification_status, p.provider_coverage_status,
                   p.agreement_status, a.id AS agreement_id
            FROM participation_products p
            JOIN participation_agreements a ON a.product_id = p.product_id
            WHERE p.product_id = %s
              AND LOWER(p.payment_provider) = LOWER(%s)
              AND p.platform_account_ref IS NOT NULL
              AND p.platform_account_ref = %s
              AND p.platform_product_ref IS NOT NULL
              AND p.platform_product_ref = %s
              AND (p.platform_price_ref IS NULL OR p.platform_price_ref = %s)
              AND p.product_verification_status = 'verified'
              AND p.provider_coverage_status = 'supported'
              AND p.agreement_status = 'accepted'
              AND a.status = 'accepted'
              AND a.accepted_at IS NOT NULL
              AND a.effective_at <= COALESCE(%s, NOW())
              AND (a.expires_at IS NULL OR a.expires_at > COALESCE(%s, NOW()))
            ORDER BY a.effective_at DESC
            LIMIT 1
            """,
            (data["product_id"], provider, data.get("provider_account_ref"),
             data.get("provider_product_ref"), data.get("provider_price_ref"), occurred_at, occurred_at),
        ).fetchone()
        if eligible is None:
            raise ValueError("Product, provider coverage or accepted agreement is not eligible")
        if eligible["transaction_currency"].strip().upper() != currency:
            raise ValueError("Transaction currency does not match the registered product currency")
        amounts = calculate_product_participation(
            int(data["gross_amount_minor"]),
            int(data.get("sales_tax_minor", 0)),
            int(data.get("refunded_ex_tax_minor", 0)),
            int(eligible["participation_rate_bps"]),
        )
        row = conn.execute(
            """
            INSERT INTO participation_transactions (
                provider, provider_account_ref, provider_event_id,
                provider_transaction_id, event_type, product_id, agreement_id,
                currency, currency_exponent, gross_amount_minor, sales_tax_minor,
                refunded_ex_tax_minor, qualifying_base_minor, greenco_share_minor,
                customer_remainder_minor, payment_status, settlement_status,
                provider_event_verified, occurred_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s
            )
            ON CONFLICT (provider, provider_event_id) DO NOTHING
            RETURNING id, provider_event_id, provider_transaction_id,
                      product_id, currency, qualifying_base_minor,
                      greenco_share_minor, customer_remainder_minor
            """,
            (
                provider, data.get("provider_account_ref"),
                data["provider_event_id"], data["provider_transaction_id"],
                event_type, data["product_id"],
                eligible["agreement_id"], currency, exponent,
                amounts["gross_amount_minor"], amounts["sales_tax_minor"],
                amounts["refunded_ex_tax_minor"], amounts["qualifying_base_minor"],
                amounts["greenco_share_minor"],
                amounts["customer_share_before_processing_fees_minor"],
                data["payment_status"], data.get("settlement_status", "pending"),
                occurred_at,
            ),
        ).fetchone()
        if row is not None:
            return {"duplicate": False, "transaction": row}
        existing = conn.execute(
            """
            SELECT id, provider_event_id, provider_transaction_id, product_id,
                   provider_account_ref, event_type, currency, currency_exponent, gross_amount_minor,
                   sales_tax_minor, refunded_ex_tax_minor, qualifying_base_minor,
                   greenco_share_minor, customer_remainder_minor, payment_status,
                   settlement_status
            FROM participation_transactions
            WHERE provider = %s AND provider_event_id = %s
            """,
            (provider, data["provider_event_id"]),
        ).fetchone()
        if existing is None:
            raise RuntimeError("Idempotency record could not be reconciled")
        expected = (
            data["provider_transaction_id"], data["product_id"], data.get("provider_account_ref"),
            event_type, currency, exponent, amounts["gross_amount_minor"],
            amounts["sales_tax_minor"], amounts["refunded_ex_tax_minor"],
            data["payment_status"], data.get("settlement_status", "pending"),
        )
        actual = (
            existing["provider_transaction_id"], existing["product_id"], existing["provider_account_ref"],
            existing["event_type"], existing["currency"], existing["currency_exponent"], existing["gross_amount_minor"],
            existing["sales_tax_minor"], existing["refunded_ex_tax_minor"],
            existing["payment_status"], existing["settlement_status"],
        )
        if actual != expected:
            raise ValueError("Conflicting data received for an already processed provider event ID")
        return {"duplicate": True, "transaction": existing}


def record_verified_participation_adjustment(data):
    """Append a verified refund/dispute/chargeback event without overwriting the original sale."""
    from revenue_share import calculate_product_participation

    if data.get("provider_event_verified") is not True:
        raise ValueError("Provider event signature must be verified before adjustment insertion")
    adjustment_type = data.get("adjustment_type")
    if adjustment_type not in {"refund", "chargeback", "dispute", "correction"}:
        raise ValueError("Unsupported adjustment type")
    amount = data["amount_minor"]
    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
        raise ValueError("Adjustment amount must be a non-negative integer in minor units")
    provider = str(data["provider"]).strip().lower()
    if not provider or not str(data.get("provider_event_id", "")).strip() or not str(data.get("provider_transaction_id", "")).strip():
        raise ValueError("Provider, event and transaction references are required")
    if not str(data.get("provider_account_ref", "")).strip():
        raise ValueError("Provider account reference is required for adjustment matching")
    currency = str(data["currency"]).strip().upper()
    exponent = data.get("currency_exponent")
    if not currency:
        raise ValueError("Adjustment currency is required")
    if not isinstance(exponent, int) or isinstance(exponent, bool) or not 0 <= exponent <= 18:
        raise ValueError("Provider currency exponent must be supplied as an integer from 0 to 18")
    split = calculate_product_participation(amount)
    with connection() as conn:
        original = conn.execute(
            """
            SELECT id, currency, currency_exponent, qualifying_base_minor
            FROM participation_transactions
            WHERE provider = %s AND provider_transaction_id = %s
              AND provider_account_ref = %s
            """,
            (provider, data["provider_transaction_id"], data.get("provider_account_ref")),
        ).fetchone()
        if original is None:
            raise ValueError("Original provider transaction was not found")
        if original["currency"].strip().upper() != currency:
            raise ValueError("Adjustment currency does not match the original transaction")
        if original["currency_exponent"] != exponent:
            raise ValueError("Adjustment currency precision does not match the original transaction")
        existing_event = conn.execute(
            """
            SELECT amount_minor
            FROM participation_transaction_adjustments
            WHERE provider = %s AND provider_event_id = %s
            """,
            (provider, data["provider_event_id"]),
        ).fetchone()
        previous_adjustments = conn.execute(
            """
            SELECT COALESCE(SUM(amount_minor), 0) AS total
            FROM participation_transaction_adjustments
            WHERE transaction_id = %s
              AND adjustment_type IN ('refund', 'chargeback', 'correction')
            """,
            (original["id"],),
        ).fetchone()
        prior_total_excluding_this_event = previous_adjustments["total"] - (existing_event["amount_minor"] if existing_event else 0)
        if adjustment_type in {"refund", "chargeback", "correction"} and prior_total_excluding_this_event + amount > original["qualifying_base_minor"]:
            raise ValueError("Cumulative refund/chargeback adjustments exceed the original qualifying amount")
        if adjustment_type == "dispute":
            share_reversal = 0
            customer_reversal = 0
        else:
            split = calculate_product_participation(amount)
            share_reversal = split["greenco_share_minor"]
            customer_reversal = split["customer_share_before_processing_fees_minor"]
        row = conn.execute(
            """
            INSERT INTO participation_transaction_adjustments (
                provider, provider_event_id, provider_transaction_id,
                transaction_id, adjustment_type, amount_minor,
                greenco_share_reversal_minor, customer_reversal_minor,
                currency, currency_exponent, reason, provider_event_verified, occurred_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s)
            ON CONFLICT (provider, provider_event_id) DO NOTHING
            RETURNING id, transaction_id, adjustment_type, amount_minor,
                      greenco_share_reversal_minor, customer_reversal_minor, currency, currency_exponent
            """,
            (
                provider, data["provider_event_id"],
                data["provider_transaction_id"], original["id"], adjustment_type,
                amount, share_reversal, customer_reversal,
                currency, exponent, data.get("reason"), data.get("occurred_at"),
            ),
        ).fetchone()
        if row is not None:
            return {"duplicate": False, "adjustment": row}
        existing = conn.execute(
            """
            SELECT id, transaction_id, adjustment_type, amount_minor,
                   greenco_share_reversal_minor, customer_reversal_minor, currency, currency_exponent
            FROM participation_transaction_adjustments
            WHERE provider = %s AND provider_event_id = %s
            """,
            (provider, data["provider_event_id"]),
        ).fetchone()
        if existing is None:
            raise RuntimeError("Adjustment idempotency record could not be reconciled")
        expected = (
            original["id"], adjustment_type, amount, share_reversal,
            customer_reversal, currency, exponent,
        )
        actual = (
            existing["transaction_id"], existing["adjustment_type"], existing["amount_minor"],
            existing["greenco_share_reversal_minor"], existing["customer_reversal_minor"],
            existing["currency"], existing["currency_exponent"],
        )
        if actual != expected:
            raise ValueError("Conflicting data received for an already processed adjustment event ID")
        return {"duplicate": True, "adjustment": existing}


IP_CLEARANCE_FIELDS = {
    "protection_route": {"pending", "patent_application", "patent_assignment", "patent_license", "trade_secret", "copyright_design", "other", "no_patent_route"},
    "patent_search_status": {"pending", "in_progress", "completed"},
    "rights_status": {"pending", "filed", "acquired", "licensed", "counsel_no_patent_route"},
    "freedom_to_operate_status": {"pending", "reviewed", "concerns", "blocked"},
    "independent_review_status": {"pending", "blocked", "passed"},
}


def _ip_clearance_decision(case):
    reasons = []
    if case["patent_search_status"] != "completed":
        reasons.append("Independent patent and prior-art search is not recorded as complete")
    if not case["protection_package_presented"]:
        reasons.append("IP protection package has not been presented to the creator")
    if case["rights_status"] not in {"filed", "acquired", "licensed", "counsel_no_patent_route"}:
        reasons.append("Patent filing, acquisition, license, or counsel-approved alternative is not documented")
    if not case["rights_evidence_ref"]:
        reasons.append("Evidence of the selected IP protection route is missing")
    route_matches = {
        "filed": case["protection_route"] == "patent_application",
        "acquired": case["protection_route"] == "patent_assignment",
        "licensed": case["protection_route"] == "patent_license",
        "counsel_no_patent_route": case["protection_route"] in {"trade_secret", "copyright_design", "other", "no_patent_route"},
    }
    if case["rights_status"] in route_matches and not route_matches[case["rights_status"]]:
        reasons.append("Recorded rights disposition does not match the selected protection route")
    if not case["ownership_verified"]:
        reasons.append("Inventorship, ownership, assignment or license rights are not verified")
    if not case["confidentiality_reviewed"]:
        reasons.append("Confidentiality and access controls have not been reviewed")
    if not case["public_disclosure_reviewed"]:
        reasons.append("Patent-sensitive public disclosure review is incomplete")
    if case["freedom_to_operate_status"] != "reviewed":
        reasons.append("Qualified freedom-to-operate review is not recorded as clear")
    if not case["counsel_review_ref"]:
        reasons.append("Qualified patent counsel review evidence is missing")
    if not case["implementation_verified"]:
        reasons.append("Approved IP protection measures are not implemented and verified")
    if case["independent_review_status"] != "passed" or not case["independent_review_ref"]:
        reasons.append("Independent security/IP reviewer has not passed the case")
    if not case["owner_approval"]:
        reasons.append("Creator/owner has not approved the documented IP disposition")
    return {"allowed": not reasons, "decision_status": "cleared" if not reasons else "blocked", "reasons": reasons}


def create_ip_clearance_case(data):
    if not isinstance(data, dict):
        raise ValueError("A valid IP clearance case is required")
    product_id = data.get("product_id", "")
    product_name = data.get("product_name", "")
    creator_reference = data.get("creator_reference")
    if not isinstance(product_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}", product_id.strip()):
        raise ValueError("A valid GreenCo product reference is required")
    product_id = product_id.strip()
    if not isinstance(product_name, str) or not product_name.strip() or len(product_name.strip()) > 180:
        raise ValueError("Product name is required")
    product_name = product_name.strip()
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in product_name):
        raise ValueError("Product name contains unsupported control characters")
    if creator_reference is not None and (
        not isinstance(creator_reference, str) or len(creator_reference) > 180
        or any(ord(ch) < 32 or ord(ch) == 127 for ch in creator_reference)
    ):
        raise ValueError("Creator reference is invalid")
    with connection() as conn:
        row = conn.execute(
            """
            INSERT INTO ip_clearance_cases (product_id, product_name, creator_reference)
            VALUES (%s, %s, %s)
            ON CONFLICT (product_id) DO NOTHING
            RETURNING *
            """,
            (product_id, product_name, creator_reference),
        ).fetchone()
        if row is None:
            raise ValueError("An IP clearance case already exists for this product reference")
        conn.execute(
            """
            INSERT INTO ip_clearance_events (product_id, actor_type, event_type, decision_status, details)
            VALUES (%s, 'administrator', 'case_created', 'blocked', %s::jsonb)
            """,
            (product_id, json.dumps({"product_name": product_name})),
        )
        return row


def list_ip_clearance_cases(limit=200):
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM ip_clearance_cases ORDER BY updated_at DESC LIMIT %s",
            (limit,),
        ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["gate"] = _ip_clearance_decision(item)
            result.append(item)
        return result


def update_ip_clearance_case(product_id, data, actor_type="administrator"):
    if not isinstance(actor_type, str) or actor_type not in {"administrator", "independent_guard"}:
        raise ValueError("Unsupported IP clearance actor type")
    if not isinstance(product_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}", product_id):
        raise ValueError("Invalid product reference")
    if not isinstance(data, dict) or any(not isinstance(key, str) for key in data):
        raise ValueError("IP clearance update must be an object with text keys")
    if actor_type == "administrator" and any(key.startswith("independent_review_") for key in data):
        raise ValueError("Only the separately authenticated independent reviewer may set its review fields")
    allowed_boolean = {
        "protection_package_presented", "ownership_verified", "confidentiality_reviewed",
        "public_disclosure_reviewed", "implementation_verified", "owner_approval",
    }
    allowed_text = {"rights_evidence_ref", "jurisdictions", "counsel_review_ref", "independent_review_ref", "independent_review_summary"}
    allowed_keys = set(IP_CLEARANCE_FIELDS) | allowed_boolean | allowed_text | {"independent_review_sources"}
    if set(data) - allowed_keys:
        raise ValueError("Unsupported IP clearance update field")
    updates = {}
    for key, allowed in IP_CLEARANCE_FIELDS.items():
        if key in data:
            if not isinstance(data[key], str) or data[key] not in allowed:
                raise ValueError("Invalid " + key)
            updates[key] = data[key]
    for key in allowed_boolean:
        if key in data:
            if not isinstance(data[key], bool):
                raise ValueError(key + " must be true or false")
            updates[key] = data[key]
    for key in allowed_text:
        if key in data:
            value = data[key]
            if not isinstance(value, str):
                raise ValueError(key + " must be text")
            value = value.strip()
            if len(value) > 2000:
                raise ValueError(key + " is too long")
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise ValueError(key + " contains unsupported control characters")
            updates[key] = value or None
    if not updates:
        raise ValueError("No supported IP clearance fields were supplied")
    if actor_type == "administrator":
        # Any administrator change to case evidence invalidates the previous independent review.
        updates["independent_review_status"] = "pending"
        updates["independent_review_ref"] = None
        updates["independent_review_summary"] = None
        updates["independent_review_sources"] = "[]"
    if actor_type == "independent_guard":
        allowed_guard_fields = {"independent_review_status", "independent_review_ref", "independent_review_summary", "independent_review_sources"}
        if set(updates) - allowed_guard_fields:
            raise ValueError("Independent reviewer may only record its own review result")
        if not isinstance(data.get("independent_review_ref"), str) or not data["independent_review_ref"].strip():
            raise ValueError("Independent review evidence reference is required")
        updates["independent_review_ref"] = data["independent_review_ref"].strip()[:1000]
        if not isinstance(data.get("independent_review_summary"), str) or not data["independent_review_summary"].strip():
            raise ValueError("Independent review summary is required")
        updates["independent_review_summary"] = data["independent_review_summary"].strip()[:5000]
        sources = data.get("independent_review_sources", [])
        if not isinstance(sources, list) or len(sources) > 30 or any(
            not isinstance(x, str) or len(x) > 1000 or any(ord(ch) < 32 or ord(ch) == 127 for ch in x)
            for x in sources
        ):
            raise ValueError("Independent review sources must be a list of at most 30 short references")
        updates["independent_review_sources"] = json.dumps(sources)
    with connection() as conn:
        current = conn.execute(
            "SELECT * FROM ip_clearance_cases WHERE product_id = %s FOR UPDATE",
            (product_id,),
        ).fetchone()
        if current is None:
            return None
        merged = dict(current)
        merged.update(updates)
        gate = _ip_clearance_decision(merged)
        updates["decision_status"] = gate["decision_status"]
        assignments = ", ".join(key + " = %s" for key in updates)
        values = list(updates.values()) + [product_id]
        row = conn.execute(
            "UPDATE ip_clearance_cases SET " + assignments + ", updated_at = NOW() WHERE product_id = %s RETURNING *",
            values,
        ).fetchone()
        conn.execute(
            """
            INSERT INTO ip_clearance_events (product_id, actor_type, event_type, decision_status, details)
            VALUES (%s, %s, 'case_updated', %s, %s::jsonb)
            """,
            (product_id, actor_type, gate["decision_status"], json.dumps(updates, default=str)),
        )
        result = dict(row)
        result["gate"] = _ip_clearance_decision(result)
        return result


def get_ip_clearance_case(product_id):
    with connection() as conn:
        row = conn.execute("SELECT * FROM ip_clearance_cases WHERE product_id = %s", (product_id,)).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["gate"] = _ip_clearance_decision(result)
        return result


def list_ip_clearance_events(product_id, limit=200):
    with connection() as conn:
        return conn.execute(
            """
            SELECT id, product_id, actor_type, event_type, decision_status, details, created_at
            FROM ip_clearance_events WHERE product_id = %s
            ORDER BY created_at DESC LIMIT %s
            """,
            (product_id, limit),
        ).fetchall()


def production_release_decision(product_id):
    case = get_ip_clearance_case(product_id)
    if case is None:
        return {"allowed": False, "decision_status": "blocked", "reasons": ["No IP clearance case exists"]}
    return case["gate"]



def create_program_artifact(data):
    """Persist a generated source artifact under the authenticated owner account."""
    required = ("artifact_id", "owner_email", "title", "language", "filename", "source_text", "source_sha256")
    if any(not isinstance(data.get(key), str) or not data[key].strip() for key in required):
        raise ValueError("Program artifact fields are incomplete")
    sensitivity = data.get("data_sensitivity", "unknown")
    if not isinstance(sensitivity, str) or sensitivity not in {"public", "internal", "confidential", "regulated", "unknown"}:
        raise ValueError("Program artifact data_sensitivity is invalid")
    encoded = data["source_text"].encode("utf-8")
    if len(encoded) > 100_000:
        raise ValueError("Program artifact exceeds the storage limit")
    if not re.fullmatch(r"[a-f0-9]{64}", data["source_sha256"].lower()):
        raise ValueError("Program artifact checksum is invalid")
    if not hashlib.sha256(encoded).hexdigest() == data["source_sha256"].lower():
        raise ValueError("Program artifact checksum does not match its source")
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO program_artifacts (
                artifact_id, owner_email, title, language, filename, source_text, source_sha256,
                data_sensitivity
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING artifact_id, title, language, filename, source_sha256, data_sensitivity, created_at, expires_at
            """,
            tuple(data[key] for key in required) + (sensitivity,),
        ).fetchone()


def get_program_artifact(artifact_id, owner_email):
    """Fetch an unexpired artifact only for the owner who created it."""
    with connection() as conn:
        return conn.execute(
            """
            SELECT artifact_id, owner_email, title, language, filename,
                   source_text, source_sha256, data_sensitivity, created_at, expires_at
            FROM program_artifacts
            WHERE artifact_id = %s AND owner_email = %s AND expires_at > NOW()
            """,
            (artifact_id, owner_email),
        ).fetchone()


def create_program_sandbox_run(run_id, owner_email, artifact_id):
    """Create a durable execution record before provisioning a remote sandbox."""
    if not all(isinstance(value, str) and value.strip() for value in (run_id, owner_email, artifact_id)):
        raise ValueError("Sandbox run identifiers are required")
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO program_sandbox_runs (run_id, owner_email, artifact_id, status)
            VALUES (%s, %s, %s, 'requested')
            RETURNING run_id, owner_email, artifact_id, sandbox_id, status, created_at, updated_at
            """,
            (run_id, owner_email, artifact_id),
        ).fetchone()


def update_program_sandbox_run(run_id, owner_email, *, status, sandbox_id=None,
                               exit_code=None, output_text="", error_message=""):
    allowed = {"requested", "running", "cancellation_requested", "passed", "failed", "cancelled", "cleanup_unconfirmed"}
    if status not in allowed:
        raise ValueError("Unsupported sandbox run status")
    if len(output_text.encode("utf-8")) > 64_000:
        raise ValueError("Sandbox output exceeds the storage limit")
    if len(error_message) > 500:
        error_message = error_message[:500]
    with connection() as conn:
        return conn.execute(
            """
            UPDATE program_sandbox_runs
            SET sandbox_id = COALESCE(%s, sandbox_id),
                status = %s, exit_code = %s, output_text = %s,
                error_message = %s, updated_at = NOW(),
                completed_at = CASE WHEN %s IN ('passed', 'failed', 'cancelled', 'cleanup_unconfirmed')
                                    THEN NOW() ELSE completed_at END
            WHERE run_id = %s AND owner_email = %s
            RETURNING run_id, owner_email, artifact_id, sandbox_id, status,
                      exit_code, output_text, error_message, created_at, updated_at, completed_at
            """,
            (sandbox_id, status, exit_code, output_text, error_message, status, run_id, owner_email),
        ).fetchone()


def request_program_sandbox_cancel(run_id, owner_email):
    """Request cancellation without allowing one member to affect another's run."""
    with connection() as conn:
        return conn.execute(
            """
            UPDATE program_sandbox_runs
            SET status = 'cancellation_requested', updated_at = NOW()
            WHERE run_id = %s AND owner_email = %s
              AND status IN ('requested', 'running')
            RETURNING run_id, owner_email, artifact_id, sandbox_id, status,
                      exit_code, output_text, error_message, created_at, updated_at, completed_at
            """,
            (run_id, owner_email),
        ).fetchone()

def get_program_sandbox_run(run_id, owner_email):
    with connection() as conn:
        return conn.execute(
            """
            SELECT run_id, owner_email, artifact_id, sandbox_id, status,
                   exit_code, output_text, error_message, created_at, updated_at, completed_at
            FROM program_sandbox_runs
            WHERE run_id = %s AND owner_email = %s
            """,
            (run_id, owner_email),
        ).fetchone()


def create_agent_learning_signal(signal):
    """Persist a minimized, non-sensitive coding-agent learning signal."""
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO agent_learning_signals (signal_id, domain, outcome, issue, lesson)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING signal_id, domain, outcome, issue, lesson, created_at
            """,
            (signal["id"], signal["domain"], signal["outcome"], signal["issue"], signal["lesson"]),
        ).fetchone()


def list_agent_learning_signals(limit=500):
    limit = max(1, min(int(limit), 2000))
    with connection() as conn:
        return conn.execute(
            """
            SELECT signal_id, domain, outcome, issue, lesson, created_at
            FROM agent_learning_signals ORDER BY created_at DESC LIMIT %s
            """,
            (limit,),
        ).fetchall()


def create_agent_evolution_proposal(proposal):
    """Persist an owner-reviewable improvement proposal."""
    import json
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO agent_evolution_proposals (
                proposal_id, title, domain, rationale, proposed_change,
                protected_areas, blocked_areas, status, execution_authorized,
                deployment_authorized
            ) VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, FALSE, FALSE)
            RETURNING *
            """,
            (
                proposal["id"], proposal["title"], proposal["domain"], proposal["rationale"],
                proposal["proposed_change"], json.dumps(proposal["protected_areas"]),
                json.dumps(proposal["blocked_areas"]), proposal["status"],
            ),
        ).fetchone()


def list_agent_evolution_proposals(limit=200):
    limit = max(1, min(int(limit), 1000))
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM agent_evolution_proposals ORDER BY created_at DESC LIMIT %s",
            (limit,),
        ).fetchall()


def review_agent_evolution_proposal(proposal_id, decision):
    """Atomically review a proposal; protected areas cannot pass this gate."""
    status = "rejected" if decision == "reject" else "approved_for_isolated_build"
    authorized = decision == "approve_for_isolated_build"
    with connection() as conn:
        return conn.execute(
            """
            UPDATE agent_evolution_proposals
            SET status = %s, reviewed_at = NOW(), execution_authorized = %s,
                deployment_authorized = FALSE
            WHERE proposal_id = %s
              AND jsonb_array_length(blocked_areas) = 0
              AND status = 'awaiting_owner_review'
            RETURNING *
            """,
            (status, authorized, str(proposal_id)),
        ).fetchone()


def create_concierge_task(task_id, member_id, title, details="", priority="normal"):
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO concierge_tasks (task_id, member_id, title, details, priority)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING task_id, member_id, title, details, priority, status, created_at, updated_at
            """,
            (task_id, str(member_id), title, details, priority),
        ).fetchone()


def list_concierge_tasks(member_id, limit=100):
    limit = max(1, min(int(limit), 200))
    with connection() as conn:
        return conn.execute(
            """
            SELECT task_id, member_id, title, details, priority, status, created_at, updated_at
            FROM concierge_tasks WHERE member_id = %s
            ORDER BY created_at DESC LIMIT %s
            """,
            (str(member_id), limit),
        ).fetchall()


def update_concierge_task(task_id, member_id, *, status):
    allowed = {"open", "in_progress", "blocked", "completed", "cancelled"}
    if status not in allowed:
        raise ValueError("Unsupported task status")
    with connection() as conn:
        return conn.execute(
            """
            UPDATE concierge_tasks SET status = %s, updated_at = NOW()
            WHERE task_id = %s AND member_id = %s
            RETURNING task_id, member_id, title, details, priority, status, created_at, updated_at
            """,
            (status, str(task_id), str(member_id)),
        ).fetchone()
