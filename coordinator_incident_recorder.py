"""Direct, role-scoped critical-incident commands and append-only incident recording.

This is deliberately separate from the routine coordinator work-order queue.
Nothing activates automatically: the owner-authenticated Concierge route must
explicitly declare an incident using the confirmation phrase.
"""
from __future__ import annotations

import json
import math
import re
import threading
import uuid
from typing import Any

import database


ACTIVATION_CONFIRMATION = "GREENCO: ACTIVATE CRITICAL INCIDENT"
INCIDENT_TYPE = "SITE_DOWNING_CRITICAL"

# Six distinct registered specialists. These are command recipients, not a claim
# that each module is currently running; command receipt is proven by an ack.
SPECIALIST_ROLE_MAP = {
    "programmer": "greenco-program-creation-ai",
    "coder": "greenco-fix-coding-ai",
    "librarian": "greenco-librarian",
    "operations": "greenco-coordination-ai",
    "qa": "greenco-reasoning-core",
    "evolver": "greenco-program-evolution-ai",
}

# Clearances authorize only bounded inspection/advisory work. They never execute
# code, mutate protected data, change permissions, spend money, merge, or deploy.
EMERGENCY_ACTION_CATALOG = {
    "inspect_service_health": {"role": "operations", "mode": "read_only"},
    "inspect_ai_presence": {"role": "operations", "mode": "read_only"},
    "inspect_queue_backlog": {"role": "operations", "mode": "read_only"},
    "inspect_matrix_status": {"role": "librarian", "mode": "read_only"},
    "inspect_librarian_receipts": {"role": "librarian", "mode": "read_only"},
    "verify_data_provenance": {"role": "qa", "mode": "read_only"},
    "run_scoped_regression": {"role": "qa", "mode": "test_only"},
    "prepare_recovery_plan": {"role": "programmer", "mode": "advisory_only"},
    "prepare_code_repair": {"role": "coder", "mode": "proposal_only"},
    "compare_historical_incident": {"role": "evolver", "mode": "advisory_only"},
}

class IncidentRecorderError(ValueError):
    """Invalid incident, command, or clearance request."""


class IncidentRecorderUnavailable(RuntimeError):
    """Incident persistence is not available in this runtime."""


_LOCAL_EVENT_LOCK = threading.RLock()
_LOCAL_EVENT_CHECKPOINTS = []
_MAX_LOCAL_EVENT_CHECKPOINTS = 500


def _text(value: Any, field: str, maximum: int = 500, *, required: bool = True) -> str:
    if not isinstance(value, str):
        raise IncidentRecorderError(field + " must be text.")
    value = value.strip()
    if required and not value:
        raise IncidentRecorderError(field + " is required.")
    if len(value) > maximum:
        raise IncidentRecorderError(field + " is too long.")
    return value


def _safe_object(value: Any, field: str, maximum: int = 8000) -> dict:
    if not isinstance(value, dict):
        raise IncidentRecorderError(field + " must be an object.")
    forbidden = {"password", "secret", "token", "authorization", "cookie",
                 "api_key", "database_url", "connection_string", "private_key"}
    def inspect(item: Any, depth: int = 0) -> None:
        if depth > 5:
            raise IncidentRecorderError(field + " is nested too deeply.")
        if isinstance(item, dict):
            for key, child in item.items():
                if not isinstance(key, str) or len(key) > 80:
                    raise IncidentRecorderError(field + " contains an invalid key.")
                if key.strip().lower() in forbidden:
                    raise IncidentRecorderError(field + " must not contain credentials or secrets.")
                inspect(child, depth + 1)
        elif isinstance(item, list):
            if len(item) > 50:
                raise IncidentRecorderError(field + " contains too many items.")
            for child in item:
                inspect(child, depth + 1)
        elif isinstance(item, str):
            if len(item) > 2000:
                raise IncidentRecorderError(field + " contains an oversized text value.")
        elif isinstance(item, float) and not math.isfinite(item):
            raise IncidentRecorderError(field + " contains a non-finite number.")
        elif item is not None and not isinstance(item, (bool, int, float)):
            raise IncidentRecorderError(field + " contains an unsupported value.")
    inspect(value)
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if len(encoded.encode("utf-8")) > maximum:
        raise IncidentRecorderError(field + " is too large.")
    return value


def _evidence_refs(value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) > 20:
        raise IncidentRecorderError("evidence_refs must be a list of at most 20 references.")
    return [_text(item, "evidence reference", 500) for item in value]


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def ensure_schema() -> None:
    """Create the incident recorder schema idempotently on the configured DB."""
    if not database.database_url():
        raise IncidentRecorderUnavailable("Incident recorder database is not configured.")
    import greenco_ai_registry
    greenco_ai_registry.ensure_schema()
    greenco_ai_registry.register_core_components()
    database.initialize_once()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_critical_incidents (
                incident_id UUID PRIMARY KEY,
                activation_key VARCHAR(120) NOT NULL UNIQUE,
                incident_type VARCHAR(48) NOT NULL,
                severity VARCHAR(16) NOT NULL CHECK (severity IN ('critical','high')),
                title VARCHAR(240) NOT NULL,
                scope JSONB NOT NULL,
                evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
                status VARCHAR(16) NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','closed')),
                declared_by VARCHAR(160) NOT NULL,
                final_report JSONB,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                closed_at TIMESTAMPTZ
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_emergency_commands (
                command_id UUID PRIMARY KEY,
                incident_id UUID NOT NULL REFERENCES greenco_critical_incidents(incident_id) ON DELETE RESTRICT,
                target_ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                target_role VARCHAR(32) NOT NULL,
                command_type VARCHAR(64) NOT NULL,
                objective VARCHAR(500) NOT NULL,
                payload JSONB NOT NULL DEFAULT '{}'::jsonb,
                status VARCHAR(16) NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','acknowledged','in_progress','completed','blocked','failed')),
                idempotency_key VARCHAR(180) NOT NULL UNIQUE,
                last_message VARCHAR(1000) NOT NULL DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                acknowledged_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                completed_at TIMESTAMPTZ
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_ai_emergency_work_items (
                work_item_id UUID PRIMARY KEY,
                incident_id UUID NOT NULL REFERENCES greenco_critical_incidents(incident_id) ON DELETE RESTRICT,
                command_id UUID NOT NULL UNIQUE REFERENCES greenco_emergency_commands(command_id) ON DELETE RESTRICT,
                ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                role VARCHAR(32) NOT NULL,
                state VARCHAR(16) NOT NULL
                    CHECK (state IN ('open','acknowledged','in_progress','completed','blocked','failed')),
                objective VARCHAR(500) NOT NULL,
                notes JSONB NOT NULL DEFAULT '[]'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_critical_incident_events (
                event_id UUID PRIMARY KEY,
                incident_id UUID NOT NULL REFERENCES greenco_critical_incidents(incident_id) ON DELETE RESTRICT,
                idempotency_key VARCHAR(200) NOT NULL,
                event_type VARCHAR(64) NOT NULL,
                actor_id VARCHAR(160) NOT NULL,
                actor_role VARCHAR(32) NOT NULL DEFAULT 'system',
                target_ai_id VARCHAR(80),
                target_role VARCHAR(32),
                payload JSONB NOT NULL DEFAULT '{}'::jsonb,
                recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE (incident_id, idempotency_key)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_incident_event_outbox (
                event_id UUID PRIMARY KEY,
                incident_id UUID NOT NULL REFERENCES greenco_critical_incidents(incident_id) ON DELETE RESTRICT,
                idempotency_key VARCHAR(200) NOT NULL,
                event_type VARCHAR(64) NOT NULL,
                actor_id VARCHAR(160) NOT NULL,
                actor_role VARCHAR(32) NOT NULL DEFAULT 'system',
                target_ai_id VARCHAR(80),
                target_role VARCHAR(32),
                payload JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE (incident_id, idempotency_key)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS greenco_emergency_commands_target_state_idx
            ON greenco_emergency_commands (target_ai_id, status, created_at)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS greenco_incident_events_timeline_idx
            ON greenco_critical_incident_events (incident_id, recorded_at, event_id)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS greenco_ai_emergency_work_items_owner_idx
            ON greenco_ai_emergency_work_items (ai_id, state, updated_at)
        """)
        conn.execute("""
            CREATE OR REPLACE FUNCTION greenco_reject_incident_event_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'critical incident events are append-only';
            END;
            $$ LANGUAGE plpgsql
        """)
        conn.execute("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_trigger
                    WHERE tgname = 'greenco_critical_incident_events_append_only'
                ) THEN
                    EXECUTE 'CREATE TRIGGER greenco_critical_incident_events_append_only
                    BEFORE UPDATE OR DELETE ON greenco_critical_incident_events
                    FOR EACH ROW EXECUTE FUNCTION greenco_reject_incident_event_mutation()';
                END IF;
            END;
            $$
        """)


def flush_pending_events(limit: int = 100) -> int:
    """Move durable outbox events into the immutable timeline; never edits timeline rows."""
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 500:
        raise IncidentRecorderError("limit must be between 1 and 500.")
    ensure_schema()
    moved = 0
    with _LOCAL_EVENT_LOCK:
        local_pending = list(_LOCAL_EVENT_CHECKPOINTS)
    if local_pending:
        with database.connection() as conn:
            for event in local_pending:
                conn.execute("""
                    INSERT INTO greenco_incident_event_outbox (
                        event_id,incident_id,idempotency_key,event_type,actor_id,
                        actor_role,target_ai_id,target_role,payload
                    ) VALUES (%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb)
                    ON CONFLICT (incident_id,idempotency_key) DO NOTHING
                """, (event["event_id"],event["incident_id"],event["idempotency_key"],
                      event["event_type"],event["actor_id"],event["actor_role"],
                      event["target_ai_id"],event["target_role"],_json(event["payload"])))
        local_ids = {event["event_id"] for event in local_pending}
        with _LOCAL_EVENT_LOCK:
            _LOCAL_EVENT_CHECKPOINTS[:] = [
                event for event in _LOCAL_EVENT_CHECKPOINTS if event["event_id"] not in local_ids
            ]
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT event_id::text AS event_id,incident_id::text AS incident_id,
                   idempotency_key,event_type,actor_id,actor_role,target_ai_id,
                   target_role,payload
            FROM greenco_incident_event_outbox
            ORDER BY created_at,event_id
            LIMIT %s FOR UPDATE SKIP LOCKED
        """, (limit,)).fetchall()
        for row in rows:
            conn.execute("""
                INSERT INTO greenco_critical_incident_events (
                    event_id,incident_id,idempotency_key,event_type,actor_id,
                    actor_role,target_ai_id,target_role,payload
                ) VALUES (%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb)
                ON CONFLICT (incident_id,idempotency_key) DO NOTHING
            """, (row["event_id"],row["incident_id"],row["idempotency_key"],
                  row["event_type"],row["actor_id"],row["actor_role"],
                  row["target_ai_id"],row["target_role"],_json(row["payload"])))
            conn.execute("DELETE FROM greenco_incident_event_outbox WHERE event_id=%s::uuid",
                         (row["event_id"],))
            moved += 1
    return moved


def _append_event(conn, incident_id: str, event_type: str, actor_id: str,
                  actor_role: str, payload: dict, idempotency_key: str,
                  target_ai_id: str | None = None, target_role: str | None = None) -> str:
    """Use a savepoint so timeline sink errors never roll back specialist commands."""
    event_id = str(uuid.uuid4())
    values = (event_id,incident_id,idempotency_key,event_type,actor_id,
              actor_role,target_ai_id,target_role,_json(payload))
    try:
        conn.execute("SAVEPOINT greenco_incident_event_write")
        try:
            conn.execute("""
                INSERT INTO greenco_critical_incident_events (
                    event_id,incident_id,idempotency_key,event_type,actor_id,
                    actor_role,target_ai_id,target_role,payload
                ) VALUES (%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb)
                ON CONFLICT (incident_id,idempotency_key) DO NOTHING
            """, values)
            conn.execute("RELEASE SAVEPOINT greenco_incident_event_write")
            return "durable"
        except Exception:
            conn.execute("ROLLBACK TO SAVEPOINT greenco_incident_event_write")
            try:
                conn.execute("""
                    INSERT INTO greenco_incident_event_outbox (
                        event_id,incident_id,idempotency_key,event_type,actor_id,
                        actor_role,target_ai_id,target_role,payload
                    ) VALUES (%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s,%s::jsonb)
                    ON CONFLICT (incident_id,idempotency_key) DO NOTHING
                """, values)
                conn.execute("RELEASE SAVEPOINT greenco_incident_event_write")
                return "pending_outbox"
            except Exception:
                conn.execute("ROLLBACK TO SAVEPOINT greenco_incident_event_write")
                conn.execute("RELEASE SAVEPOINT greenco_incident_event_write")
                with _LOCAL_EVENT_LOCK:
                    if len(_LOCAL_EVENT_CHECKPOINTS) >= _MAX_LOCAL_EVENT_CHECKPOINTS:
                        return "local_checkpoint_full"
                    _LOCAL_EVENT_CHECKPOINTS.append({
                        "event_id":event_id,"incident_id":incident_id,
                        "idempotency_key":idempotency_key,"event_type":event_type,
                        "actor_id":actor_id,"actor_role":actor_role,
                        "target_ai_id":target_ai_id,"target_role":target_role,
                        "payload":payload,"recorded_at":"local-checkpoint",
                    })
                return "pending_local_checkpoint"
    except Exception:
        with _LOCAL_EVENT_LOCK:
            if len(_LOCAL_EVENT_CHECKPOINTS) >= _MAX_LOCAL_EVENT_CHECKPOINTS:
                return "local_checkpoint_full"
            _LOCAL_EVENT_CHECKPOINTS.append({
                "event_id":event_id,"incident_id":incident_id,
                "idempotency_key":idempotency_key,"event_type":event_type,
                "actor_id":actor_id,"actor_role":actor_role,
                "target_ai_id":target_ai_id,"target_role":target_role,
                "payload":payload,"recorded_at":"local-checkpoint",
            })
        return "pending_local_checkpoint"


def activate_critical_incident(*, title: str, scope: dict, evidence_refs: list,
                               declared_by: str, idempotency_key: str,
                               confirmation: str, severity: str = "critical") -> dict:
    """Create the incident and directly address six specialists, bypassing routine work orders."""
    if confirmation != ACTIVATION_CONFIRMATION:
        raise IncidentRecorderError("Explicit critical-incident activation confirmation is required.")
    if severity not in {"critical", "high"}:
        raise IncidentRecorderError("Unsupported incident severity.")
    title = _text(title, "title", 240)
    declared_by = _text(declared_by, "declared_by", 160)
    idempotency_key = _text(idempotency_key, "idempotency_key", 120)
    scope = _safe_object(scope, "scope", 4000)
    evidence_refs = _evidence_refs(evidence_refs)
    ensure_schema()
    with database.connection() as conn:
        existing = conn.execute("""
            SELECT incident_id::text AS incident_id
            FROM greenco_critical_incidents WHERE activation_key=%s
        """, (idempotency_key,)).fetchone()
        if existing:
            return get_incident(existing["incident_id"])
        incident_id = str(uuid.uuid4())
        conn.execute("""
            INSERT INTO greenco_critical_incidents (
                incident_id,activation_key,incident_type,severity,title,scope,
                evidence_refs,declared_by
            ) VALUES (%s::uuid,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s)
        """, (incident_id,idempotency_key,INCIDENT_TYPE,severity,title,
              _json(scope),_json(evidence_refs),declared_by))
        _append_event(conn, incident_id, "incident_activated", declared_by, "concierge",
                      {"incident_type": INCIDENT_TYPE, "severity": severity,
                       "title": title, "scope": scope, "evidence_refs": evidence_refs},
                      "activation:" + idempotency_key)
        for role, ai_id in SPECIALIST_ROLE_MAP.items():
            command_id = str(uuid.uuid4())
            objective = "Respond to critical incident: " + title
            payload = {"incident_type": INCIDENT_TYPE, "scope": scope,
                       "evidence_refs": evidence_refs, "response_role": role}
            conn.execute("""
                INSERT INTO greenco_emergency_commands (
                    command_id,incident_id,target_ai_id,target_role,command_type,
                    objective,payload,idempotency_key
                ) VALUES (%s::uuid,%s::uuid,%s,%s,'critical_incident_response',%s,%s::jsonb,%s)
            """, (command_id,incident_id,ai_id,role,objective,_json(payload),
                  incident_id + ":" + role))
            conn.execute("""
                INSERT INTO greenco_ai_emergency_work_items (
                    work_item_id,incident_id,command_id,ai_id,role,state,objective
                ) VALUES (%s::uuid,%s::uuid,%s::uuid,%s,%s,'open',%s)
            """, (str(uuid.uuid4()),incident_id,command_id,ai_id,role,objective))
            _append_event(conn, incident_id, "specialist_command_dispatched",
                          "greenco-master-concierge", "concierge",
                          {"command_id": command_id, "objective": objective},
                          "dispatch:" + role, ai_id, role)
    return get_incident(incident_id)


def claim_commands(ai_id: str, limit: int = 5, incident_id: str | None = None) -> list[dict]:
    """Let one registered specialist acknowledge only commands addressed to itself."""
    if ai_id not in set(SPECIALIST_ROLE_MAP.values()):
        raise IncidentRecorderError("AI is not an authorized emergency specialist.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
        raise IncidentRecorderError("limit must be between 1 and 20.")
    if incident_id is not None:
        try:
            incident_id = str(uuid.UUID(str(incident_id)))
        except (ValueError, TypeError, AttributeError):
            raise IncidentRecorderError("incident_id must be a UUID.")
    ensure_schema()
    claimed = []
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT c.command_id::text AS command_id,c.incident_id::text AS incident_id,
                   c.target_ai_id,c.target_role,c.command_type,c.objective,c.payload
            FROM greenco_emergency_commands c
            JOIN greenco_critical_incidents i ON i.incident_id=c.incident_id
            WHERE c.target_ai_id=%s AND c.status='pending' AND i.status='active'
              AND (%s::uuid IS NULL OR c.incident_id=%s::uuid)
            ORDER BY c.created_at
            LIMIT %s
            FOR UPDATE OF c SKIP LOCKED
        """, (ai_id,incident_id,incident_id,limit)).fetchall()
        for row in rows:
            command_id = row["command_id"]
            conn.execute("""
                UPDATE greenco_emergency_commands
                SET status='acknowledged',acknowledged_at=NOW(),updated_at=NOW()
                WHERE command_id=%s::uuid AND status='pending'
            """, (command_id,))
            conn.execute("""
                UPDATE greenco_ai_emergency_work_items
                SET state='acknowledged',updated_at=NOW()
                WHERE command_id=%s::uuid AND ai_id=%s
            """, (command_id,ai_id))
            _append_event(conn,row["incident_id"],"specialist_acknowledged",ai_id,
                          row["target_role"],{"command_id":command_id},
                          "ack:" + command_id,ai_id,row["target_role"])
            claimed.append({**dict(row),"status":"acknowledged"})
    if claimed:
        import greenco_ai_registry
        greenco_ai_registry.record_heartbeat(
            ai_id, note="Acknowledged direct critical-incident command",
            presence={"current_activity":"Working a direct critical-incident command",
                      "active_work_order_id":"none"}
        )
    return claimed


def list_agent_emergency_work_items(ai_id: str, limit: int = 50) -> list[dict]:
    """Return only the emergency work records owned by the requesting specialist."""
    if ai_id not in set(SPECIALIST_ROLE_MAP.values()):
        raise IncidentRecorderError("AI is not an authorized emergency specialist.")
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 100:
        raise IncidentRecorderError("limit must be between 1 and 100.")
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT work_item_id::text AS work_item_id,incident_id::text AS incident_id,
                   command_id::text AS command_id,ai_id,role,state,objective,notes,
                   created_at,updated_at
            FROM greenco_ai_emergency_work_items
            WHERE ai_id=%s
            ORDER BY updated_at DESC
            LIMIT %s
        """, (ai_id,limit)).fetchall()
    return [dict(row) for row in rows]


def record_command_result(*, command_id: str, ai_id: str, status: str,
                          message: str, idempotency_key: str,
                          evidence_refs: list | None = None) -> dict:
    """Append a specialist result and update only that specialist's own command/work record."""
    try:
        command_id = str(uuid.UUID(str(command_id)))
    except (ValueError, TypeError, AttributeError):
        raise IncidentRecorderError("command_id must be a UUID.")
    if ai_id not in set(SPECIALIST_ROLE_MAP.values()):
        raise IncidentRecorderError("AI is not an authorized emergency specialist.")
    if status not in {"in_progress","completed","blocked","failed"}:
        raise IncidentRecorderError("Unsupported specialist result status.")
    message = _text(message, "message", 1000)
    idempotency_key = _text(idempotency_key, "idempotency_key", 120)
    evidence_refs = _evidence_refs(evidence_refs or [])
    ensure_schema()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT incident_id::text AS incident_id,target_role,status AS previous_status
            FROM greenco_emergency_commands
            WHERE command_id=%s::uuid AND target_ai_id=%s
            FOR UPDATE
        """, (command_id,ai_id)).fetchone()
        if not row:
            raise IncidentRecorderError("Command was not assigned to this AI.")
        if row["previous_status"] in {"completed","blocked","failed"}:
            raise IncidentRecorderError("This emergency command is already terminal.")
        if row["previous_status"] not in {"acknowledged","in_progress"}:
            raise IncidentRecorderError("The specialist must claim and acknowledge the command before reporting a result.")
        conn.execute("""
            UPDATE greenco_emergency_commands
            SET status=%s,last_message=%s,updated_at=NOW(),
                completed_at=CASE WHEN %s THEN NOW() ELSE NULL END
            WHERE command_id=%s::uuid AND target_ai_id=%s
        """, (status,message,status in {"completed","blocked","failed"},command_id,ai_id))
        conn.execute("""
            UPDATE greenco_ai_emergency_work_items
            SET state=%s,updated_at=NOW(),
                notes=notes || %s::jsonb
            WHERE command_id=%s::uuid AND ai_id=%s
        """, (status,_json([{"message":message,"evidence_refs":evidence_refs}]),command_id,ai_id))
        _append_event(conn,row["incident_id"],"specialist_" + status,ai_id,
                      row["target_role"],
                      {"command_id":command_id,"message":message,"evidence_refs":evidence_refs},
                      "result:" + command_id + ":" + idempotency_key,ai_id,row["target_role"])
        result = conn.execute("""
            SELECT command_id::text AS command_id,status,last_message,updated_at
            FROM greenco_emergency_commands WHERE command_id=%s::uuid
        """, (command_id,)).fetchone()
    return dict(result)


def issue_clearance(*, incident_id: str, action_id: str, authorized_role: str,
                    target_scope: dict, preconditions: str, expected_effect: str,
                    stop_threshold: str, rollback_or_recovery: str,
                    evidence_reference: str, issued_by: str,
                    idempotency_key: str) -> dict:
    """Record a scoped clearance; this function does not execute the action."""
    try:
        incident_id = str(uuid.UUID(str(incident_id)))
    except (ValueError, TypeError, AttributeError):
        raise IncidentRecorderError("incident_id must be a UUID.")
    action = EMERGENCY_ACTION_CATALOG.get(action_id)
    if not action or action["role"] != authorized_role:
        raise IncidentRecorderError("Action is not in the pre-approved catalog for that role.")
    target_scope = _safe_object(target_scope,"target_scope",2000)
    fields = {
        "preconditions": _text(preconditions,"preconditions",1000),
        "expected_effect": _text(expected_effect,"expected_effect",1000),
        "stop_threshold": _text(stop_threshold,"stop_threshold",1000),
        "rollback_or_recovery": _text(rollback_or_recovery,"rollback_or_recovery",1000),
        "evidence_reference": _text(evidence_reference,"evidence_reference",500),
    }
    issued_by = _text(issued_by,"issued_by",160)
    idempotency_key = _text(idempotency_key,"idempotency_key",120)
    ensure_schema()
    payload = {"action_id":action_id,"mode":action["mode"],"authorized_role":authorized_role,
               "target_ai_id":SPECIALIST_ROLE_MAP[authorized_role],
               "target_scope":target_scope,**fields}
    with database.connection() as conn:
        row = conn.execute("""
            SELECT status FROM greenco_critical_incidents WHERE incident_id=%s::uuid
        """, (incident_id,)).fetchone()
        if not row or row["status"] != "active":
            raise IncidentRecorderError("Clearance requires an active incident.")
        event_status = _append_event(
            conn,incident_id,"clearance_issued",issued_by,"concierge",payload,
            "clearance:" + idempotency_key,SPECIALIST_ROLE_MAP[authorized_role],authorized_role
        )
    return {"incident_id":incident_id,"clearance":payload,"executed":False,
            "clearance_recorded":event_status in {"durable","pending_outbox"},
            "event_log_persistence":event_status}


def stand_down_incident(*, incident_id: str, final_report: dict, closed_by: str) -> dict:
    """Close only after all six roles are accounted for and QA/Operations accept recovery."""
    try:
        incident_id = str(uuid.UUID(str(incident_id)))
    except (ValueError, TypeError, AttributeError):
        raise IncidentRecorderError("incident_id must be a UUID.")
    final_report = _safe_object(final_report,"final_report",8000)
    closed_by = _text(closed_by,"closed_by",160)
    ensure_schema()
    with database.connection() as conn:
        incident = conn.execute("""
            SELECT status FROM greenco_critical_incidents
            WHERE incident_id=%s::uuid FOR UPDATE
        """, (incident_id,)).fetchone()
        if not incident or incident["status"] != "active":
            raise IncidentRecorderError("Incident is not active.")
        rows = conn.execute("""
            SELECT target_role,status FROM greenco_emergency_commands
            WHERE incident_id=%s::uuid
        """, (incident_id,)).fetchall()
        states = {row["target_role"]:row["status"] for row in rows}
        if set(states) != set(SPECIALIST_ROLE_MAP):
            raise IncidentRecorderError("All six specialist roles must be accounted for.")
        if states.get("qa") != "completed" or states.get("operations") != "completed":
            raise IncidentRecorderError("Independent QA and Operations must complete their recovery checks.")
        if any(value not in {"completed","blocked"} for value in states.values()):
            raise IncidentRecorderError("Every specialist must complete or document a blocker before stand-down.")
        conn.execute("""
            UPDATE greenco_critical_incidents
            SET status='closed',final_report=%s::jsonb,closed_at=NOW()
            WHERE incident_id=%s::uuid
        """, (_json(final_report),incident_id))
        event_status = _append_event(
            conn,incident_id,"incident_stood_down",closed_by,"concierge",
            {"final_report":final_report,"specialist_states":states},
            "stand-down:" + incident_id
        )
        if event_status == "local_checkpoint_full":
            raise IncidentRecorderError("Stand-down held because the local event checkpoint is full.")
        if event_status == "local_checkpoint_full":
            raise IncidentRecorderError("Stand-down held because the local event checkpoint is full.")
    result = get_incident(incident_id)
    result["stand_down_event_persistence"] = event_status
    return result


def get_incident(incident_id: str) -> dict | None:
    try:
        incident_id = str(uuid.UUID(str(incident_id)))
    except (ValueError, TypeError, AttributeError):
        raise IncidentRecorderError("incident_id must be a UUID.")
    ensure_schema()
    with database.connection() as conn:
        incident = conn.execute("""
            SELECT incident_id::text AS incident_id,incident_type,severity,title,scope,
                   evidence_refs,status,declared_by,final_report,created_at,closed_at
            FROM greenco_critical_incidents WHERE incident_id=%s::uuid
        """, (incident_id,)).fetchone()
        if not incident:
            return None
        commands = conn.execute("""
            SELECT command_id::text AS command_id,target_ai_id,target_role,command_type,
                   objective,payload,status,last_message,created_at,acknowledged_at,
                   updated_at,completed_at
            FROM greenco_emergency_commands
            WHERE incident_id=%s::uuid ORDER BY created_at,target_role
        """, (incident_id,)).fetchall()
        events = conn.execute("""
            SELECT event_id::text AS event_id,idempotency_key,event_type,actor_id,
                   actor_role,target_ai_id,target_role,payload,recorded_at
            FROM greenco_critical_incident_events
            WHERE incident_id=%s::uuid
            UNION ALL
            SELECT event_id::text AS event_id,idempotency_key,event_type,actor_id,
                   actor_role,target_ai_id,target_role,payload,created_at AS recorded_at
            FROM greenco_incident_event_outbox
            WHERE incident_id=%s::uuid
            ORDER BY recorded_at,event_id
        """, (incident_id,incident_id)).fetchall()
    with database.connection() as conn:
        outbox_pending = conn.execute(
            "SELECT COUNT(*) AS count FROM greenco_incident_event_outbox WHERE incident_id=%s::uuid",
            (incident_id,),
        ).fetchone()["count"]
    local_events = [x for x in _LOCAL_EVENT_CHECKPOINTS if x["incident_id"] == incident_id]
    try:
        flush_pending_events()
    except Exception:
        pass
    return {"incident":dict(incident),"commands":[dict(x) for x in commands],
            "events":[dict(x) for x in events] + local_events,
            "event_log_append_only":True,
            "event_log_outbox_pending":outbox_pending,
            "event_log_local_checkpoint_pending":len(local_events),
            "uses_routine_work_order_queue":False}


def list_incidents(limit: int = 25) -> list[dict]:
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 100:
        raise IncidentRecorderError("limit must be between 1 and 100.")
    ensure_schema()
    with database.connection() as conn:
        rows=conn.execute("""
            SELECT incident_id::text AS incident_id,incident_type,severity,title,
                   status,declared_by,created_at,closed_at
            FROM greenco_critical_incidents
            ORDER BY created_at DESC LIMIT %s
        """,(limit,)).fetchall()
    return [dict(x) for x in rows]
