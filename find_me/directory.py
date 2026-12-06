"""Isolated Find Me AI discovery directory.

The directory stores bounded identity/presence metadata only. It is not a
knowledge store, task queue, secret vault, or authorization system.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import psycopg
from psycopg.rows import dict_row

FORBIDDEN_DATABASE_ID = "dpg-dc8464h5efls73a8u210-a"
LEASE_SECONDS = 120
FRESHNESS_SECONDS = 180


class FindMeError(RuntimeError):
    """Find Me configuration, identity, or directory operation failed."""


def _database_config() -> tuple[str, str]:
    dsn = os.getenv("GREENCO_FIND_ME_DATABASE_URL", "").strip()
    expected_id = os.getenv("GREENCO_FIND_ME_EXPECTED_DATABASE_ID", "").strip()
    actual_id = os.getenv("GREENCO_FIND_ME_DATABASE_ID", "").strip()
    if not dsn or not expected_id or not actual_id:
        raise FindMeError("Dedicated Find Me database is not configured.")
    if actual_id != expected_id:
        raise FindMeError("Find Me database identity does not match its approved resource ID.")
    if actual_id == FORBIDDEN_DATABASE_ID:
        raise FindMeError("Protected shared database cannot be used for Find Me.")
    parsed = urlsplit(dsn)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
        raise FindMeError("Find Me database URL is invalid.")
    local_test_allowed = os.getenv("GREENCO_FIND_ME_ALLOW_LOCAL_TEST_DATABASE", "").strip() == "1"
    app_dsn = os.getenv("DATABASE_URL", "").strip()
    app_parsed = urlsplit(app_dsn) if app_dsn else None
    if app_parsed and parsed.hostname == app_parsed.hostname:
        same_local_host = parsed.hostname in {"localhost", "127.0.0.1"}
        if not (local_test_allowed and same_local_host and parsed.path != app_parsed.path):
            raise FindMeError("Find Me must not reuse the application or Matrix database; it requires a separate database resource.")
    if actual_id not in parsed.hostname:
        if not local_test_allowed or parsed.hostname not in {"localhost", "127.0.0.1"}:
            raise FindMeError("Find Me database host does not prove the approved resource identity.")
    return dsn, actual_id


def configuration_status() -> dict:
    """Return non-secret configuration status; never reveal the DSN."""
    try:
        _, resource_id = _database_config()
    except FindMeError as exc:
        return {"configured": False, "status": "not_configured", "reason": str(exc)}
    return {"configured": True, "status": "configured_not_connection_verified",
            "database_resource_id": resource_id}


def _connect():
    dsn, _ = _database_config()
    return psycopg.connect(dsn, connect_timeout=5, row_factory=dict_row)


def ensure_schema() -> None:
    """Create only the Find Me control-plane tables in its explicitly isolated DB."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS find_me_agents (
                ai_id VARCHAR(160) PRIMARY KEY,
                display_name VARCHAR(200) NOT NULL,
                role_name VARCHAR(160) NOT NULL,
                module_ref VARCHAR(240) NOT NULL,
                service_id VARCHAR(200) NOT NULL,
                tenant_scope VARCHAR(160) NOT NULL,
                approved_channel_id VARCHAR(200) NOT NULL,
                declared_capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
                availability VARCHAR(24) NOT NULL DEFAULT 'unknown'
                    CHECK (availability IN ('available','busy','degraded','offline','unknown')),
                operational_state VARCHAR(32) NOT NULL DEFAULT 'unknown',
                revoked BOOLEAN NOT NULL DEFAULT FALSE,
                last_authenticated_heartbeat TIMESTAMPTZ,
                lease_expires_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS find_me_agent_events (
                event_id BIGSERIAL PRIMARY KEY,
                ai_id VARCHAR(160) NOT NULL,
                event_type VARCHAR(40) NOT NULL,
                observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                correlation_id VARCHAR(160),
                note VARCHAR(500)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS find_me_agents_scope_lease_idx
            ON find_me_agents (tenant_scope, lease_expires_at)
        """)


def register_agent(*, ai_id: str, display_name: str, role_name: str,
                   module_ref: str, service_id: str, tenant_scope: str,
                   approved_channel_id: str, declared_capabilities: list[str]) -> dict:
    """Register stable identity; conflicting ownership/role is rejected, not overwritten."""
    import json
    fields = [
        (ai_id, 160), (display_name, 200), (role_name, 160),
        (module_ref, 240), (service_id, 200), (tenant_scope, 160),
        (approved_channel_id, 200),
    ]
    if any(not isinstance(value, str) or not value.strip() or len(value) > limit
           for value, limit in fields):
        raise FindMeError("Required identity fields are invalid or exceed their storage bounds.")
    if not isinstance(declared_capabilities, list) or len(declared_capabilities) > 40:
        raise FindMeError("Declared capabilities must be a bounded list.")
    if any(not isinstance(v, str) or not v.strip() or len(v) > 100 for v in declared_capabilities):
        raise FindMeError("A declared capability is invalid.")
    ensure_schema()
    conflict = False
    created = False
    with _connect() as conn:
        existing = conn.execute(
            "SELECT service_id, role_name, tenant_scope FROM find_me_agents WHERE ai_id=%s FOR UPDATE",
            (ai_id,),
        ).fetchone()
        if existing:
            if (existing["service_id"], existing["role_name"], existing["tenant_scope"]) != (
                service_id, role_name, tenant_scope
            ):
                conn.execute(
                    "INSERT INTO find_me_agent_events(ai_id,event_type,note) VALUES (%s,'identity_conflict',%s)",
                    (ai_id, "Conflicting service, role, or tenant ownership quarantined."),
                )
                conflict = True
        else:
            conn.execute("""
                INSERT INTO find_me_agents
                    (ai_id,display_name,role_name,module_ref,service_id,tenant_scope,
                     approved_channel_id,declared_capabilities)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
            """, (ai_id, display_name, role_name, module_ref, service_id, tenant_scope,
                  approved_channel_id, json.dumps(declared_capabilities)))
            conn.execute(
                "INSERT INTO find_me_agent_events(ai_id,event_type,note) VALUES (%s,'registered','Identity registered; reachability not yet verified.')",
                (ai_id,),
            )
            created = True
    if conflict:
        raise FindMeError("Identity conflict quarantined; existing directory record was not overwritten.")
    return {"registered": True, "created": created, "ai_id": ai_id}


def record_heartbeat(*, ai_id: str, authenticated_service_id: str,
                     tenant_scope: str, correlation_id: str) -> dict:
    """Record heartbeat only when the authenticated transport identity matches."""
    heartbeat_fields = (
        (ai_id, 160), (authenticated_service_id, 200),
        (tenant_scope, 160), (correlation_id, 160),
    )
    if any(not isinstance(value, str) or not value.strip() or len(value) > limit
           for value, limit in heartbeat_fields):
        raise FindMeError("Heartbeat identity fields are required and bounded.")
    ensure_schema()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=LEASE_SECONDS)
    with _connect() as conn:
        row = conn.execute(
            "SELECT service_id, tenant_scope, revoked FROM find_me_agents WHERE ai_id=%s FOR UPDATE",
            (ai_id,),
        ).fetchone()
        if not row or row["revoked"]:
            raise FindMeError("Agent is unknown or revoked.")
        if row["service_id"] != authenticated_service_id or row["tenant_scope"] != tenant_scope:
            raise FindMeError("Authenticated service identity or tenant scope mismatch.")
        conn.execute("""
            UPDATE find_me_agents SET last_authenticated_heartbeat=%s,
                lease_expires_at=%s, updated_at=NOW(), availability='available'
            WHERE ai_id=%s
        """, (now, expires, ai_id))
        conn.execute("""
            INSERT INTO find_me_agent_events(ai_id,event_type,correlation_id,note)
            VALUES (%s,'heartbeat',%s,'Authenticated heartbeat accepted.')
        """, (ai_id, correlation_id))
    return {"accepted": True, "ai_id": ai_id, "lease_expires_at": expires.isoformat()}


def discover_agents(*, tenant_scope: str, role_name: str | None = None,
                    freshness_seconds: int = FRESHNESS_SECONDS) -> list[dict]:
    """Return fresh, non-revoked metadata; a result is not proof of contactability."""
    if not isinstance(tenant_scope, str) or not tenant_scope.strip():
        raise FindMeError("Tenant scope is required.")
    if isinstance(freshness_seconds, bool) or not 1 <= freshness_seconds <= 900:
        raise FindMeError("Freshness window is outside allowed bounds.")
    ensure_schema()
    with _connect() as conn:
        rows = conn.execute("""
            SELECT ai_id,display_name,role_name,module_ref,approved_channel_id,
                   declared_capabilities,availability,operational_state,
                   last_authenticated_heartbeat,lease_expires_at
            FROM find_me_agents
            WHERE tenant_scope=%s AND revoked=FALSE
              AND lease_expires_at > NOW()
              AND last_authenticated_heartbeat > NOW() - (%s * INTERVAL '1 second')
              AND (%s::text IS NULL OR role_name=%s)
            ORDER BY role_name, ai_id
        """, (tenant_scope, freshness_seconds, role_name, role_name)).fetchall()
    return [dict(row) for row in rows]


def revoke_agent(*, ai_id: str, note: str) -> dict:
    """Revoke discovery eligibility; does not revoke transport credentials."""
    if not isinstance(note, str) or not note.strip() or len(note) > 500:
        raise FindMeError("A bounded revocation reason is required.")
    ensure_schema()
    with _connect() as conn:
        row = conn.execute(
            "UPDATE find_me_agents SET revoked=TRUE,availability='offline',lease_expires_at=NULL,updated_at=NOW() "
            "WHERE ai_id=%s RETURNING ai_id", (ai_id,)
        ).fetchone()
        if not row:
            raise FindMeError("Unknown Find Me agent.")
        conn.execute(
            "INSERT INTO find_me_agent_events(ai_id,event_type,note) VALUES (%s,'revoked',%s)",
            (ai_id, note),
        )
    return {"revoked": True, "ai_id": ai_id}
