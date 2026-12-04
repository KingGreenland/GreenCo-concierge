"""Default-deny, member-directed access grants for external Concierge integrations."""
import json
import hashlib
import uuid
from datetime import datetime, timedelta, timezone
import database

RESOURCE_TYPES = {"cloud_folder", "cloud_file", "email_account", "calendar", "cad_workspace", "automation_endpoint", "external_api"}
ACTIONS = {"read", "create", "update", "delete", "send", "execute"}
MAX_GRANT_SECONDS = 30 * 24 * 60 * 60


class AccessGrantError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_access_grants (
                grant_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                resource_type VARCHAR(40) NOT NULL,
                resource_ref TEXT NOT NULL,
                purpose VARCHAR(240) NOT NULL,
                actions JSONB NOT NULL,
                persistent BOOLEAN NOT NULL DEFAULT FALSE,
                expires_at TIMESTAMPTZ NOT NULL,
                revoked_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_access_grants_member_idx ON member_access_grants(member_id, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_access_audit (
                event_id BIGSERIAL PRIMARY KEY,
                member_id UUID NOT NULL,
                grant_id UUID,
                event_type VARCHAR(32) NOT NULL,
                resource_type VARCHAR(40) NOT NULL,
                resource_ref_hash CHAR(64) NOT NULL,
                purpose VARCHAR(240) NOT NULL,
                action VARCHAR(24),
                outcome VARCHAR(24) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_access_audit_member_idx ON member_access_audit(member_id, created_at DESC)")


def _clean(value, label, maximum):
    if not isinstance(value, str):
        raise AccessGrantError(f"{label} is required.")
    value = value.strip()
    if not value or len(value) > maximum or any(ord(ch) < 32 for ch in value):
        raise AccessGrantError(f"{label} must be 1 to {maximum} valid characters.")
    return value


def _validate(resource_type, resource_ref, purpose, actions):
    if resource_type not in RESOURCE_TYPES:
        raise AccessGrantError("This external resource type is not supported.")
    resource_ref = _clean(resource_ref, "A selected resource reference", 512)
    purpose = _clean(purpose, "A clear task purpose", 240)
    if not isinstance(actions, list) or not actions or len(actions) > len(ACTIONS):
        raise AccessGrantError("Choose one or more specific permitted actions.")
    if any(not isinstance(item, str) or item not in ACTIONS for item in actions) or len(set(actions)) != len(actions):
        raise AccessGrantError("One or more requested actions are invalid or duplicated.")
    return resource_ref, purpose, sorted(actions)


def create_grant(member_id, payload):
    if not isinstance(payload, dict):
        raise AccessGrantError("A member authorization request is required.")
    resource_ref, purpose, actions = _validate(payload.get("resource_type"), payload.get("resource_ref"), payload.get("purpose"), payload.get("actions"))
    persistent = payload.get("persistent") is True
    duration = payload.get("duration_seconds", MAX_GRANT_SECONDS if persistent else 3600)
    maximum = MAX_GRANT_SECONDS if persistent else 3600
    if isinstance(duration, bool) or not isinstance(duration, int) or duration < 60 or duration > maximum:
        raise AccessGrantError("Grant duration is outside the permitted range.")
    grant_id = str(uuid.uuid4())
    expires = datetime.now(timezone.utc) + timedelta(seconds=duration)
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO member_access_grants(grant_id,member_id,resource_type,resource_ref,purpose,actions,persistent,expires_at)
            VALUES(%s::uuid,%s::uuid,%s,%s,%s,%s::jsonb,%s,%s)
        """, (grant_id, member_id, payload["resource_type"], resource_ref, purpose, json.dumps(actions), persistent, expires))
        conn.execute("""
            INSERT INTO member_access_audit(member_id,grant_id,event_type,resource_type,resource_ref_hash,purpose,action,outcome)
            VALUES(%s::uuid,%s::uuid,'grant_created',%s,%s,%s,%s,'allowed')
        """, (member_id, grant_id, payload["resource_type"], resource_ref, purpose, hashlib.sha256(resource_ref.encode('utf-8')).hexdigest(), ",".join(actions)))
    return {"grant_id": grant_id, "resource_type": payload["resource_type"], "purpose": purpose, "actions": actions, "persistent": persistent, "expires_at": expires.isoformat(), "status": "active"}


def list_grants(member_id):
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT grant_id::text AS grant_id,resource_type,purpose,actions,persistent,expires_at,revoked_at,created_at,
              CASE WHEN revoked_at IS NOT NULL THEN 'revoked' WHEN expires_at<=NOW() THEN 'expired' ELSE 'active' END AS status
            FROM member_access_grants WHERE member_id=%s::uuid ORDER BY created_at DESC LIMIT 100
        """, (member_id,)).fetchall()
    return [dict(row) for row in rows]


def revoke_grant(member_id, grant_id):
    try:
        grant_id = str(uuid.UUID(str(grant_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise AccessGrantError("Invalid authorization reference.") from exc
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_access_grants SET revoked_at=NOW()
            WHERE member_id=%s::uuid AND grant_id=%s::uuid AND revoked_at IS NULL
            RETURNING grant_id,resource_type,resource_ref,purpose
        """, (member_id, grant_id)).fetchone()
        if not row:
            return False
        conn.execute("""
            INSERT INTO member_access_audit(member_id,grant_id,event_type,resource_type,resource_ref_hash,purpose,outcome)
            VALUES(%s::uuid,%s::uuid,'grant_revoked',%s,encode(digest(%s,'sha256'),'hex'),%s,'revoked')
        """, (member_id, grant_id, row["resource_type"], hashlib.sha256(row["resource_ref"].encode('utf-8')).hexdigest(), row["purpose"]))
    return True


def authorize_access(member_id, grant_id, resource_type, resource_ref, action):
    """Call immediately before each connector operation; absent/expired/revoked grants deny."""
    try:
        grant_id = str(uuid.UUID(str(grant_id)))
        resource_ref, _, _ = _validate(resource_type, resource_ref, "connector operation", [action])
    except (AccessGrantError, ValueError, TypeError, AttributeError):
        return False
    with database.connection() as conn:
        row = conn.execute("""
            SELECT actions,purpose FROM member_access_grants
            WHERE grant_id=%s::uuid AND member_id=%s::uuid AND resource_type=%s AND resource_ref=%s
              AND revoked_at IS NULL AND expires_at>NOW()
        """, (grant_id, member_id, resource_type, resource_ref)).fetchone()
        allowed = bool(row and action in (row["actions"] or []))
        conn.execute("""
            INSERT INTO member_access_audit(member_id,grant_id,event_type,resource_type,resource_ref_hash,purpose,action,outcome)
            VALUES(%s::uuid,%s::uuid,'access_attempt',%s,encode(digest(%s,'sha256'),'hex'),%s,%s,%s)
        """, (member_id, grant_id, resource_type, hashlib.sha256(resource_ref.encode('utf-8')).hexdigest(), row["purpose"] if row else "unmatched_or_expired_grant", action, "allowed" if allowed else "denied"))
    return allowed


def capability_report():
    return {"default": "deny", "member_scoped": True, "resource_and_action_bound": True, "task_grant_default_seconds": 3600, "persistent_grant_requires_explicit_choice": True, "persistent_grant_max_seconds": MAX_GRANT_SECONDS, "revocation": True, "audit_log": True, "external_connectors_enforced": False, "status": "grant_registry_ready_connector_integration_pending"}
