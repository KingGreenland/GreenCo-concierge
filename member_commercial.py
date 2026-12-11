"""Member-scoped commercial identity, licenses and billing attribution.

All writes are trusted-server operations. Customer routes are read-only and
scoped to the member resolved from the signed HttpOnly session. This module
does not collect payments, create payouts, or permit self-service license grants.
"""
import json
import re
import uuid
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime

import database

LICENSE_STATUSES = {"active", "suspended", "revoked", "expired"}
BILLING_STATES = {"unbilled", "invoice_pending", "paid", "refunded", "void"}
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
CODE_RE = re.compile(r"^[a-z][a-z0-9_.:-]{2,79}$")
BASE_LICENSE = "greenco.concierge.member"
BASE_PERMISSIONS = [
    "account.read", "account.update", "concierge.basic",
    "workspace.read", "workspace.write", "business.matrix.create",
    "business.matrix.read", "communications.read", "communications.send",
    "creator.plan", "creator.artifact", "license.read",
    "billing.read", "activity.read",
]


class CommercialAccessError(ValueError):
    pass


def _member_uuid(value):
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise CommercialAccessError("A valid authenticated member ID is required.") from None


def _clean_audit_text(value, field, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise CommercialAccessError(field + " is invalid.")
    value = value.strip()
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise CommercialAccessError(field + " contains unsupported control characters.")
    return value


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
                commission_base_minor BIGINT NOT NULL DEFAULT 0 CHECK (commission_base_minor >= 0),
                commission_amount_minor BIGINT NOT NULL DEFAULT 0 CHECK (commission_amount_minor >= 0),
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
    member_id = _member_uuid(member_id)
    initialize()
    import member_identity
    with database.connection() as conn:
        # Serialize baseline-license provisioning for this member. Without this
        # transaction-scoped lock, simultaneous registrations can both observe
        # no row and create duplicate baseline entitlements.
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            ("greenco:base-license:" + str(member_id),),
        )
        row = conn.execute("""
            SELECT license_id::text AS license_id FROM member_licenses
            WHERE member_id=%s::uuid AND license_code=%s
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
        """, (str(uuid.uuid4()), str(member_id), BASE_LICENSE, json.dumps(BASE_PERMISSIONS))).fetchone()
        license_id = row["license_id"]
        # Keep entitlement creation and its audit event in one transaction.
        member_identity.record_event_in_connection(
            conn, member_id, "license.assigned", "license", license_id,
            {"license_code": BASE_LICENSE, "approval_ref": "system:free-baseline"},
        )
        return license_id


def list_licenses(member_id):
    member_id = _member_uuid(member_id)
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT license_id::text AS license_id, license_code, product_ref,
                   CASE WHEN status='active' AND expires_at IS NOT NULL AND expires_at <= NOW()
                        THEN 'expired' ELSE status END AS status,
                   permissions, terms_version, agreement_ref,
                   effective_at, expires_at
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
    try:
        member_id = _member_uuid(member_id)
    except CommercialAccessError:
        return False
    if not isinstance(permission, str) or not CODE_RE.fullmatch(permission):
        return False
    with database.connection() as conn:
        row = conn.execute("""
            SELECT 1 FROM member_licenses
            WHERE member_id=%s::uuid AND status='active'
              AND permissions ? %s
              AND effective_at <= NOW()
              AND (expires_at IS NULL OR expires_at > NOW())
            LIMIT 1
        """, (str(member_id), permission)).fetchone()
    return bool(row)


def grant_license(member_id, license_code, permissions, authorized_by,
                  approval_ref, product_ref=None, terms_version=None,
                  agreement_ref=None, expires_at=None):
    """Trusted server/admin workflow only; approval evidence is mandatory."""
    member_id = _member_uuid(member_id)
    if not isinstance(license_code, str) or not CODE_RE.fullmatch(license_code):
        raise CommercialAccessError("Invalid license code.")
    if not isinstance(permissions, list) or not permissions or len(permissions) > 80:
        raise CommercialAccessError("A bounded permission list is required.")
    if any(not isinstance(p, str) or not CODE_RE.fullmatch(p) for p in permissions):
        raise CommercialAccessError("Invalid permission code.")
    authorized_by = _clean_audit_text(authorized_by, "Authorized actor", 180)
    approval_ref = _clean_audit_text(approval_ref, "Approval reference", 180)
    terms_version = _clean_audit_text(terms_version, "Terms version", 64)
    agreement_ref = _clean_audit_text(agreement_ref, "Signed agreement reference", 180)
    if product_ref is not None:
        product_ref = _clean_audit_text(product_ref, "Product reference", 120)
    if expires_at is not None:
        try:
            expires_at = expires_at if isinstance(expires_at, datetime) else datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
            if expires_at.tzinfo is None:
                raise ValueError()
        except (TypeError, ValueError):
            raise CommercialAccessError("License expiry must be an ISO timestamp with a timezone.")
    import member_identity
    license_id = str(uuid.uuid4())
    with database.connection() as conn:
        row = conn.execute("""
            INSERT INTO member_licenses(
                license_id,member_id,license_code,product_ref,status,permissions,
                terms_version,agreement_ref,assigned_by,approval_ref,expires_at
            ) VALUES (%s::uuid,%s::uuid,%s,%s,'active',%s::jsonb,%s,%s,%s,%s,%s)
            RETURNING license_id::text AS license_id
        """, (license_id, str(member_id), license_code, product_ref,
              json.dumps(sorted(set(permissions))), terms_version, agreement_ref,
              authorized_by[:180], approval_ref[:180], expires_at)).fetchone()
        # License and its audit evidence commit or roll back together.
        license_id = row["license_id"]
        member_identity.record_event_in_connection(
            conn, member_id, "license.assigned", "license", license_id,
            {"license_code": license_code, "approval_ref": approval_ref[:100]},
        )
    return license_id


def change_license_status(member_id, license_id, new_status, authorized_by, approval_ref):
    """Trusted server/admin workflow for suspension or revocation."""
    member_id = _member_uuid(member_id)
    if not isinstance(new_status, str) or new_status not in {"suspended", "revoked", "expired", "active"}:
        raise CommercialAccessError("Invalid license status.")
    try:
        license_id = str(uuid.UUID(str(license_id)))
    except (ValueError, TypeError, AttributeError):
        raise CommercialAccessError("Invalid license identifier.")
    authorized_by = _clean_audit_text(authorized_by, "Authorized actor", 180)
    approval_ref = _clean_audit_text(approval_ref, "Approval reference", 180)
    import member_identity
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_licenses SET status=%s
            WHERE member_id=%s::uuid AND license_id=%s::uuid
            RETURNING license_code
        """, (new_status, str(member_id), str(license_id))).fetchone()
        if not row:
            return False
        event_type = "license.revoked" if new_status == "revoked" else "license.changed"
        member_identity.record_event_in_connection(
            conn, member_id, event_type, "license", str(license_id),
            {"license_code": row["license_code"], "status": new_status,
             "authorized_by": authorized_by[:100], "approval_ref": approval_ref[:100]},
        )
    return True


def associate_sale(member_id, transaction_ref, gross_amount_minor,
                  commission_base_minor, currency, source_type="vendor_sale",
                  metadata=None):
    return record_commercial_event(
        member_id, "sale:" + str(transaction_ref), "sale.attributed",
        source_type, str(transaction_ref), gross_amount_minor=gross_amount_minor,
        commission_base_minor=commission_base_minor, currency=currency,
        metadata=metadata,
    )


def associate_program_income(member_id, transaction_ref, program_ref,
                             gross_amount_minor, eligible_revenue_minor,
                             currency, *, settlement_status,
                             settlement_evidence_ref, accepted_agreement_ref,
                             metadata=None):
    """Record a 5% preview attribution with settlement and agreement references.

    The trusted caller must verify settlement and accepted terms before calling.
    This adapter validates that references are present; it does not verify provider
    signatures, settlement truth, or agreement authenticity. It writes an internal
    preview event only and never charges, collects, splits, transfers, or pays funds.
    """
    transaction_ref = _clean_audit_text(transaction_ref, "Transaction reference", 120)
    program_ref = _clean_audit_text(program_ref, "Program reference", 120)
    if settlement_status != "settled":
        raise CommercialAccessError("Only settled program-income transactions may be attributed.")
    settlement_evidence_ref = _clean_audit_text(
        settlement_evidence_ref, "Settlement evidence reference", 180
    )
    accepted_agreement_ref = _clean_audit_text(accepted_agreement_ref, "Accepted agreement reference", 180)
    if metadata is not None and not isinstance(metadata, dict):
        raise CommercialAccessError("Event metadata must be an object.")
    safe_metadata = dict(metadata or {})
    safe_metadata.update({
        "program_ref": program_ref,
        "settlement_status": settlement_status,
        "settlement_evidence_ref": settlement_evidence_ref,
        "accepted_agreement_ref": accepted_agreement_ref,
    })
    return record_commercial_event(
        member_id,
        "program-income:" + transaction_ref,
        "program.income.attributed",
        "program_income",
        transaction_ref,
        gross_amount_minor=gross_amount_minor,
        commission_base_minor=eligible_revenue_minor,
        currency=currency,
        metadata=safe_metadata,
    )


def associate_creation(member_id, creation_ref, metadata=None):
    return record_commercial_event(
        member_id, "creation:" + str(creation_ref), "creation.recorded",
        "creation", str(creation_ref), metadata=metadata,
    )


def associate_communication(member_id, communication_ref, metadata=None):
    return record_commercial_event(
        member_id, "communication:" + str(communication_ref), "communication.associated",
        "communication", str(communication_ref), metadata=metadata,
    )


def record_commercial_event(member_id, idempotency_key, event_type, source_type,
                            source_ref=None, license_id=None, gross_amount_minor=0,
                            commission_base_minor=0, currency=None, metadata=None):
    member_id = _member_uuid(member_id)
    """Append an attributable event; caller must be a trusted server workflow.

    Commission is a preview ledger only. No provider charge or payout is made.
    """
    if not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 160 or any(ord(ch) < 32 or ord(ch) == 127 for ch in idempotency_key):
        raise CommercialAccessError("A valid idempotency key is required.")
    if not isinstance(event_type, str) or not CODE_RE.fullmatch(event_type):
        raise CommercialAccessError("Invalid event type.")
    if not isinstance(source_type, str) or not CODE_RE.fullmatch(source_type):
        raise CommercialAccessError("Invalid source type.")
    if (isinstance(gross_amount_minor, bool) or not isinstance(gross_amount_minor, int)
            or isinstance(commission_base_minor, bool) or not isinstance(commission_base_minor, int)):
        raise CommercialAccessError("Amounts must be integer minor currency units.")
    gross = gross_amount_minor
    base = commission_base_minor
    if gross < 0 or base < 0 or base > gross or gross > 9_223_372_036_854_775_807:
        raise CommercialAccessError("Invalid amount or commission base.")
    if gross > 0 and currency is None:
        raise CommercialAccessError("A currency is required for monetary events.")
    if currency is not None and (not isinstance(currency, str) or not CURRENCY_RE.fullmatch(currency)):
        raise CommercialAccessError("Currency must be a three-letter uppercase ISO code.")
    commission = int((Decimal(base) * Decimal("0.05")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if metadata is not None and not isinstance(metadata, dict):
        raise CommercialAccessError("Event metadata must be an object.")
    safe_metadata = metadata or {}
    try:
        encoded = json.dumps(safe_metadata, separators=(",", ":"), ensure_ascii=True)
    except (TypeError, ValueError):
        raise CommercialAccessError("Event metadata is not valid JSON.") from None
    if len(encoded) > 2000:
        raise CommercialAccessError("Event metadata is too large.")
    if license_id is not None:
        try:
            license_id = str(uuid.UUID(str(license_id)))
        except (ValueError, TypeError, AttributeError):
            raise CommercialAccessError("Invalid license reference.")
    if source_ref is not None:
        source_ref = _clean_audit_text(source_ref, "Source reference", 180)
    event_id = str(uuid.uuid4())
    with database.connection() as conn:
        if license_id is not None:
            owned_license = conn.execute("""
                SELECT 1 FROM member_licenses
                WHERE member_id=%s::uuid AND license_id=%s::uuid
            """, (str(member_id), license_id)).fetchone()
            if not owned_license:
                raise CommercialAccessError("The license does not belong to this member.")
        row = conn.execute("""
            INSERT INTO member_commercial_events(
                event_id,member_id,idempotency_key,event_type,source_type,source_ref,
                license_id,gross_amount_minor,commission_base_minor,
                commission_amount_minor,currency,metadata
            ) VALUES (%s::uuid,%s::uuid,%s,%s,%s,%s,%s::uuid,%s,%s,%s,%s,%s::jsonb)
            ON CONFLICT(member_id,idempotency_key) DO NOTHING
            RETURNING event_id::text AS event_id
        """, (event_id, str(member_id), idempotency_key, event_type, source_type,
              str(source_ref)[:180] if source_ref else None, license_id, gross,
              base, commission, currency, encoded)).fetchone()
        created = bool(row)
        if row:
            event_id = row["event_id"]
        else:
            existing = conn.execute("""
                SELECT event_id::text AS event_id, event_type, source_type, source_ref,
                       license_id::text AS license_id, gross_amount_minor,
                       commission_base_minor, currency, metadata
                FROM member_commercial_events
                WHERE member_id=%s::uuid AND idempotency_key=%s
            """, (str(member_id), idempotency_key)).fetchone()
            if not existing:
                raise CommercialAccessError("The existing idempotency record could not be verified.")
            same_event = (
                existing["event_type"] == event_type
                and existing["source_type"] == source_type
                and existing["source_ref"] == source_ref
                and existing["license_id"] == license_id
                and int(existing["gross_amount_minor"]) == gross
                and int(existing["commission_base_minor"]) == base
                and (existing["currency"] or None) == currency
                and (existing["metadata"] or {}) == safe_metadata
            )
            if not same_event:
                raise CommercialAccessError(
                    "This idempotency key is already associated with different commercial event data."
                )
            event_id = existing["event_id"]
        if created:
            import member_identity
            # Commercial ledger entry and its identity audit must commit together.
            member_identity.record_event_in_connection(
                conn, member_id, "business.transaction.associated",
                "commercial_event", event_id,
                {"event_type": event_type, "source_type": source_type},
            )
    return event_id


def list_commercial_events(member_id, limit=50):
    member_id = _member_uuid(member_id)
    try:
        limit = max(1, min(int(limit), 100))
    except (TypeError, ValueError, OverflowError):
        limit = 50
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT event_id::text AS event_id,event_type,source_type,source_ref,
                   license_id::text AS license_id,gross_amount_minor,
                   commission_base_minor,commission_amount_minor,currency,
                   billing_state,created_at
            FROM member_commercial_events WHERE member_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (str(member_id), limit)).fetchall()
    return [{
        "event_id": r["event_id"], "event_type": r["event_type"],
        "source_type": r["source_type"], "source_ref": r["source_ref"],
        "license_id": r["license_id"], "gross_amount_minor": int(r["gross_amount_minor"]),
        "commission_base_minor": int(r["commission_base_minor"]),
        "commission_amount_minor": int(r["commission_amount_minor"]),
        "currency": r["currency"], "billing_state": r["billing_state"],
        "created_at": r["created_at"].isoformat() if r["created_at"] else None,
    } for r in rows]
