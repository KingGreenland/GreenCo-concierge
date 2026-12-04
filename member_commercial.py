"""Member-scoped commercial identity, license and billing attribution.

All writes are intended for trusted server-side workflows. Browser clients can
only read their own commercial summary through authenticated member routes.
This module never charges cards, creates payouts, or grants licenses from a
customer-supplied request.
"""
import json
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import database

LICENSE_STATUSES = {"active", "suspended", "revoked", "expired"}
BILLING_STATES = {"unbilled", "invoice_pending", "paid", "refunded", "void"}
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
CODE_RE = re.compile(r"^[a-z][a-z0-9_.:-]{2,79}$")
BASE_LICENSE = "greenco.concierge.member"
BASE_PERMISSIONS = [
    "account.read", "account.update", "concierge.basic",
    "workspace.read", "workspace.write", "license.read",
    "billing.read", "activity.read",
]


class CommercialAccessError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_licenses (
                license_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                license_code VARCHAR(80) NOT NULL,
                product_ref VARCHAR(120),
                status VARCHAR(16) NOT NULL CHECK (status IN ('active','suspended','revoked','expired')),
                permissions JSONB NOT NULL DEFAULT '[]'::jsonb,
                terms_version VARCHAR(64),
                agreement_ref VARCHAR(180),
                assigned_by VARCHAR(180) NOT NULL,
                approval_ref VARCHAR(180) NOT NULL,
                effective_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                expires_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_licenses_member_idx ON member_licenses(member_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_commercial_events (
                event_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                idempotency_key VARCHAR(160) NOT NULL,
                event_type VARCHAR(48) NOT NULL,
                source_type VARCHAR(48) NOT NULL,
                source_ref VARCHAR(180),
                license_id UUID REFERENCES member_licenses(license_id),
                gross_amount_minor BIGINT NOT NULL DEFAULT 0 CHECK (gross_amount_minor >= 0),
                currency CHAR(3),
                billing_state VARCHAR(20) NOT NULL DEFAULT 'unbilled'
                    CHECK (billing_state IN ('unbilled','invoice_pending','paid','refunded','void')),
                metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE(member_id, idempotency_key)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_commercial_events_member_idx ON member_commercial_events(member_id, created_at DESC)")


def ensure_member(member_id):
    """Assign the least-privilege free member license once, at registration."""
    initialize()
    license_id = str(uuid.uuid4())
    with database.connection() as conn:
        row = conn.execute("""
            SELECT license_id::text AS license_id FROM member_licenses
            WHERE member_id=%s::uuid AND license_code=%s
              AND status='active' AND (expires_at IS NULL OR expires_at > NOW())
            ORDER BY created_at LIMIT 1
        """, (str(member_id), BASE_LICENSE)).fetchone()
        if row:
            return row["license_id"]
        row = conn.execute("""
            INSERT INTO member_licenses(
                license_id, member_id, license_code, status, permissions,
                assigned_by, approval_ref
            ) VALUES (%s::uuid,%s::uuid,%s,'active',%s::jsonb,'system:registration','system:free-baseline')
            RETURNING license_id::text AS license_id
        """, (license_id, str(member_id), BASE_LICENSE, json.dumps(BASE_PERMISSIONS)))
    return row["license_id"]


def list_licenses(member_id):
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT license_id::text AS license_id, license_code, product_ref,
                   status, permissions, terms_version, agreement_ref,
                   effective_at, expires_at, created_at
            FROM member_licenses WHERE member_id=%s::uuid
            ORDER BY created_at DESC
        """, (str(member_id),)).fetchall()
    return [{
        "license_id": r["license_id"], "license_code": r["license_code"],
        "product_ref": r["product_ref"], "status": r["status"],
        "permissions": r["permissions"] or [], "terms_version": r["terms_version"],
        "agreement_ref": r["agreement_ref"],
        "effective_at": r["effective_at"].isoformat() if r["effective_at"] else None,
        "expires_at": r["expires_at"].isoformat() if r["expires_at"] else None,
    } for r in rows]


def has_permission(member_id, permission):
    if not isinstance(permission, str) or not CODE_RE.fullmatch(permission):
        return False
    with database.connection() as conn:
        row = conn.execute("""
            SELECT 1 FROM member_licenses
            WHERE member_id=%s::uuid AND status='active'
              AND permission_in_json(permissions, %s)
              AND effective_at <= NOW()
              AND (expires_at IS NULL OR expires_at > NOW())
            LIMIT 1
        """, (str(member_id), permission)).fetchone()
    return bool(row)


def _permission_query_compatibility():
    # Kept as a marker for migration diagnostics; permissions are queried with
    # PostgreSQL JSONB containment in has_permission below.
    return None
