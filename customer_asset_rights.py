"""Tenant-isolated customer asset identity and rights matrix.

This domain is deliberately separate from Librarian knowledge/source custody.
Only authenticated server routes may supply principal_ref; never accept it from
untrusted request JSON. This module does not infer legal ownership from creator,
billing, editing, account administration, or fork relationships.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import database
import greenco_knowledge_matrix as matrix

SCHEMA_VERSION = "customer-asset-rights/1.0.0"
ACTIONS = frozenset({
    "read", "edit", "export", "share", "index", "manage_rights", "archive", "transfer",
})
ROLES = frozenset({
    "creator", "legal_owner", "joint_owner", "licensee", "administrator",
})
TRANSFER_ACTION = "transfer"


@dataclass(frozen=True)
class AssetPrincipal:
    """Trusted identity established by the authenticated application layer."""
    principal_ref: str
    tenant_id: str


def _clean_ref(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 200:
        raise ValueError(f"{field} must be non-empty text of at most 200 characters.")
    return value.strip()


def evaluate_asset_permission(*, role: str, scopes: Iterable[str],
                               action: str, membership_active: bool = True) -> bool:
    """Pure deny-by-default policy; legal transfer is never an ordinary permission."""
    if not membership_active or role not in ROLES or action not in ACTIONS:
        return False
    if action == TRANSFER_ACTION:
        return False
    scope_set = set(scopes or ())
    if not scope_set.issubset(ACTIONS):
        return False
    if role in {"legal_owner", "joint_owner"}:
        return action in scope_set
    if role == "creator":
        return action in {"read", "edit"} and action in scope_set
    if role == "licensee":
        return action in scope_set and action not in {"manage_rights", "archive"}
    # An account administrator is not automatically a legal owner.
    if role == "administrator":
        return action in {"read", "edit"} and action in scope_set
    return False


_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS customer_asset_identities (
        tenant_id UUID PRIMARY KEY,
        identity_kind VARCHAR(16) NOT NULL CHECK (identity_kind IN ('individual','organization')),
        display_label VARCHAR(200) NOT NULL,
        identity_status VARCHAR(16) NOT NULL DEFAULT 'active'
          CHECK (identity_status IN ('active','suspended','closed')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_rights_evidence (
        evidence_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL REFERENCES customer_asset_identities(tenant_id) ON DELETE RESTRICT,
        evidence_type VARCHAR(32) NOT NULL
          CHECK (evidence_type IN ('creator_declaration','license','assignment','joint_ownership','court_order','delegation','other')),
        evidence_ref VARCHAR(500) NOT NULL,
        evidence_sha256 CHAR(64),
        created_by VARCHAR(200) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (tenant_id, evidence_id)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_rights_evidence_reviews (
        review_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL,
        evidence_id UUID NOT NULL,
        reviewer_ref VARCHAR(200) NOT NULL,
        review_status VARCHAR(16) NOT NULL
          CHECK (review_status IN ('verified','rejected','withdrawn')),
        review_note VARCHAR(1000),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        FOREIGN KEY (tenant_id, evidence_id)
          REFERENCES customer_asset_rights_evidence(tenant_id, evidence_id) ON DELETE RESTRICT
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_memberships (
        tenant_id UUID NOT NULL REFERENCES customer_asset_identities(tenant_id) ON DELETE RESTRICT,
        principal_ref VARCHAR(200) NOT NULL,
        membership_role VARCHAR(24) NOT NULL
          CHECK (membership_role IN ('member','administrator')),
        membership_status VARCHAR(16) NOT NULL DEFAULT 'active'
          CHECK (membership_status IN ('active','suspended','revoked')),
        granted_by VARCHAR(200) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        PRIMARY KEY (tenant_id, principal_ref)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_authorities (
        authority_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL REFERENCES customer_asset_identities(tenant_id) ON DELETE RESTRICT,
        principal_ref VARCHAR(200) NOT NULL,
        authority_scope VARCHAR(32) NOT NULL
          CHECK (authority_scope IN ('asset_read','asset_edit','asset_export','asset_share','rights_review')),
        evidence_ref VARCHAR(240) NOT NULL,
        granted_by VARCHAR(200) NOT NULL,
        expires_at TIMESTAMPTZ,
        authority_status VARCHAR(16) NOT NULL DEFAULT 'active'
          CHECK (authority_status IN ('active','revoked','expired')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (tenant_id, principal_ref, authority_scope, evidence_ref)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_created_assets (
        asset_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL REFERENCES customer_asset_identities(tenant_id) ON DELETE RESTRICT,
        asset_type VARCHAR(48) NOT NULL,
        title VARCHAR(300) NOT NULL,
        created_by VARCHAR(200) NOT NULL,
        asset_status VARCHAR(20) NOT NULL DEFAULT 'active'
          CHECK (asset_status IN ('active','held','archived','withdrawn')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        UNIQUE (tenant_id, asset_id)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_party_rights (
        right_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL,
        asset_id UUID NOT NULL,
        party_ref VARCHAR(200) NOT NULL,
        right_role VARCHAR(24) NOT NULL
          CHECK (right_role IN ('creator','legal_owner','joint_owner','licensee','administrator')),
        scopes TEXT[] NOT NULL DEFAULT ARRAY['read']::text[],
        evidence_id UUID NOT NULL,
        valid_from TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        valid_until TIMESTAMPTZ,
        right_status VARCHAR(16) NOT NULL DEFAULT 'active'
          CHECK (right_status IN ('active','revoked','expired')),
        created_by VARCHAR(200) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        FOREIGN KEY (tenant_id, asset_id)
          REFERENCES customer_created_assets(tenant_id, asset_id) ON DELETE RESTRICT,
        FOREIGN KEY (tenant_id, evidence_id)
          REFERENCES customer_asset_rights_evidence(tenant_id, evidence_id) ON DELETE RESTRICT,
        UNIQUE (tenant_id, asset_id, party_ref, right_role, evidence_id)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_versions (
        version_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL,
        asset_id UUID NOT NULL,
        parent_version_id UUID,
        version_label VARCHAR(120) NOT NULL,
        content_sha256 CHAR(64) NOT NULL,
        storage_ref VARCHAR(500) NOT NULL,
        created_by VARCHAR(200) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        FOREIGN KEY (tenant_id, asset_id)
          REFERENCES customer_created_assets(tenant_id, asset_id) ON DELETE RESTRICT,
        UNIQUE (tenant_id, asset_id, version_id),
        UNIQUE (tenant_id, asset_id, content_sha256),
        FOREIGN KEY (tenant_id, asset_id, parent_version_id)
          REFERENCES customer_asset_versions(tenant_id, asset_id, version_id) ON DELETE RESTRICT
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_lineage (
        lineage_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL REFERENCES customer_asset_identities(tenant_id) ON DELETE RESTRICT,
        parent_asset_id UUID NOT NULL,
        child_asset_id UUID NOT NULL,
        relationship VARCHAR(20) NOT NULL
          CHECK (relationship IN ('fork','derivative','component','revision_of','imported_from')),
        evidence_ref VARCHAR(240) NOT NULL,
        created_by VARCHAR(200) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        CHECK (parent_asset_id <> child_asset_id),
        FOREIGN KEY (tenant_id, parent_asset_id)
          REFERENCES customer_created_assets(tenant_id, asset_id) ON DELETE RESTRICT,
        FOREIGN KEY (tenant_id, child_asset_id)
          REFERENCES customer_created_assets(tenant_id, asset_id) ON DELETE RESTRICT,
        UNIQUE (tenant_id, parent_asset_id, child_asset_id, relationship)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_rights_events (
        event_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL REFERENCES customer_asset_identities(tenant_id) ON DELETE RESTRICT,
        asset_id UUID,
        event_type VARCHAR(32) NOT NULL
          CHECK (event_type IN ('asset_created','right_granted','right_revoked','transfer_proposed',
            'transfer_approved','transfer_rejected','version_added','lineage_added','exported','held','archived')),
        actor_ref VARCHAR(200) NOT NULL,
        evidence_ref VARCHAR(240),
        event_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        FOREIGN KEY (tenant_id, asset_id)
          REFERENCES customer_created_assets(tenant_id, asset_id) ON DELETE RESTRICT
    )""",
    """CREATE TABLE IF NOT EXISTS customer_asset_export_receipts (
        export_id UUID PRIMARY KEY,
        tenant_id UUID NOT NULL,
        asset_id UUID NOT NULL,
        version_id UUID NOT NULL,
        requested_by VARCHAR(200) NOT NULL,
        manifest_sha256 CHAR(64) NOT NULL,
        destination_kind VARCHAR(32) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        FOREIGN KEY (tenant_id, asset_id)
          REFERENCES customer_created_assets(tenant_id, asset_id) ON DELETE RESTRICT,
        FOREIGN KEY (tenant_id, asset_id, version_id)
          REFERENCES customer_asset_versions(tenant_id, asset_id, version_id) ON DELETE RESTRICT
    )""",
    "CREATE INDEX IF NOT EXISTS customer_asset_membership_principal_idx ON customer_asset_memberships(principal_ref, tenant_id)",
    "CREATE INDEX IF NOT EXISTS customer_asset_rights_lookup_idx ON customer_asset_party_rights(tenant_id, asset_id, party_ref, right_status)",
    "CREATE INDEX IF NOT EXISTS customer_asset_rights_evidence_review_idx ON customer_asset_rights_evidence_reviews(tenant_id, evidence_id, created_at DESC)",
    "CREATE INDEX IF NOT EXISTS customer_asset_versions_lookup_idx ON customer_asset_versions(tenant_id, asset_id, created_at DESC)",
    """CREATE OR REPLACE FUNCTION customer_asset_append_only_guard() RETURNS trigger
       LANGUAGE plpgsql AS $$ BEGIN
         RAISE EXCEPTION 'customer asset audit/evidence records are append-only';
       END $$""",
    """DO $$ BEGIN
       IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='customer_asset_rights_events_append_only') THEN
         CREATE TRIGGER customer_asset_rights_events_append_only
         BEFORE UPDATE OR DELETE ON customer_asset_rights_events
         FOR EACH ROW EXECUTE FUNCTION customer_asset_append_only_guard();
       END IF;
       IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='customer_asset_export_receipts_append_only') THEN
         CREATE TRIGGER customer_asset_export_receipts_append_only
         BEFORE UPDATE OR DELETE ON customer_asset_export_receipts
         FOR EACH ROW EXECUTE FUNCTION customer_asset_append_only_guard();
       END IF;
       IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='customer_asset_rights_evidence_append_only') THEN
         CREATE TRIGGER customer_asset_rights_evidence_append_only
         BEFORE UPDATE OR DELETE ON customer_asset_rights_evidence
         FOR EACH ROW EXECUTE FUNCTION customer_asset_append_only_guard();
       END IF;
       IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='customer_asset_rights_evidence_reviews_append_only') THEN
         CREATE TRIGGER customer_asset_rights_evidence_reviews_append_only
         BEFORE UPDATE OR DELETE ON customer_asset_rights_evidence_reviews
         FOR EACH ROW EXECUTE FUNCTION customer_asset_append_only_guard();
       END IF;
    END $$""",
]


def apply_schema() -> dict:
    """Apply additive asset-rights DDL only from the verified Clone owner runtime.

    This is never called at import/startup. Do not call until Clone database
    identity, backup/restore, and migration approval gates have passed.
    """
    matrix.require_clone_owner()
    with database.connection() as conn:
        for statement in _SCHEMA:
            conn.execute(statement)
    return {"schema_version": SCHEMA_VERSION, "tables": 11, "applied": True}


def authorize_asset_action(*, principal: AssetPrincipal, asset_id: str,
                           action: str) -> dict:
    """Check tenant membership and explicit asset rights; deny by default.

    principal must be built by a trusted authenticated server route. Never build
    it from request-body fields or caller-controlled headers.
    """
    tenant_id = _clean_ref(principal.tenant_id, "tenant_id")
    principal_ref = _clean_ref(principal.principal_ref, "principal_ref")
    asset_id = _clean_ref(asset_id, "asset_id")
    if action not in ACTIONS or action == TRANSFER_ACTION:
        return {"allowed": False, "reason": "action_requires_separate_approval"}
    with database.matrix_asset_rights_read_only_connection() as conn:
        row = conn.execute(
            """SELECT a.asset_status, m.membership_status, m.membership_role,
                      r.right_role, r.scopes
               FROM customer_created_assets a
               JOIN customer_asset_memberships m
                 ON m.tenant_id=a.tenant_id AND m.principal_ref=%s
               JOIN customer_asset_party_rights r
                 ON r.tenant_id=a.tenant_id AND r.asset_id=a.asset_id
                AND r.party_ref=%s AND r.right_status='active'
                AND r.valid_from<=NOW() AND (r.valid_until IS NULL OR r.valid_until>NOW())
               JOIN LATERAL (
                 SELECT er.review_status
                 FROM customer_asset_rights_evidence_reviews er
                 WHERE er.tenant_id=r.tenant_id AND er.evidence_id=r.evidence_id
                 ORDER BY er.created_at DESC LIMIT 1
               ) evidence_review ON evidence_review.review_status='verified'
               WHERE a.tenant_id=%s::uuid AND a.asset_id=%s::uuid
                 AND a.asset_status='active' AND m.membership_status='active'
                 AND EXISTS (
                   SELECT 1 FROM customer_asset_identities i
                   WHERE i.tenant_id=a.tenant_id AND i.identity_status='active'
                 )
               ORDER BY CASE r.right_role
                 WHEN 'legal_owner' THEN 1 WHEN 'joint_owner' THEN 2
                 WHEN 'creator' THEN 3 WHEN 'licensee' THEN 4 ELSE 5 END
               LIMIT 1""",
            (principal_ref, principal_ref, tenant_id, asset_id),
        ).fetchone()
    if not row:
        return {"allowed": False, "reason": "no_active_tenant_membership_or_asset_right"}
    scopes = row["scopes"] or []
    allowed = evaluate_asset_permission(
        role=row["right_role"], scopes=scopes, action=action,
        membership_active=row["membership_status"] == "active",
    )
    return {
        "allowed": allowed,
        "reason": "explicit_asset_right" if allowed else "scope_or_role_denied",
        "tenant_id": tenant_id,
        "asset_id": asset_id,
        "right_role": row["right_role"],
        "membership_role": row["membership_role"],
    }


def require_asset_permission(*, principal: AssetPrincipal, asset_id: str,
                             action: str) -> dict:
    result = authorize_asset_action(principal=principal, asset_id=asset_id, action=action)
    if not result["allowed"]:
        raise PermissionError(result["reason"])
    return result


def authorize_customer_asset_indexing(*, principal: AssetPrincipal, asset_id: str) -> dict:
    """Check explicit customer index permission; never performs indexing.

    Even an allowed index scope is only the rights gate. Librarian admission,
    sanitization, provenance review, and human approval remain separate gates.
    """
    result = authorize_asset_action(principal=principal, asset_id=asset_id, action="index")
    if not result["allowed"]:
        return {"decision": "DENY", "reason": result["reason"], "indexed": False}
    return {
        "decision": "HUMAN_REVIEW_REQUIRED",
        "reason": "explicit_customer_index_scope_present",
        "permission_found": True,
        "indexed": False,
        "next_gate": "librarian_admission_and_human_approval",
    }
