"""Clone-only durable state and event store for gate control.

Schema creation is migration-only. All runtime writes pass through the
identity-attested Clone database connection; no Master or production fallback.
"""
from __future__ import annotations

import json
import uuid

import database


class GateStateStoreError(RuntimeError):
    pass


def verify_schema() -> dict:
    with database.application_read_only_connection() as conn:
        row = conn.execute(
            """SELECT to_regclass('clone_gate_states') AS states,
                      to_regclass('clone_gate_protocol_states') AS protocol_states,
                      to_regclass('clone_gate_events') AS events,
                      to_regclass('clone_gate_events_gate_idx') AS gate_index"""
        ).fetchone()
    if (not row or not row.get("states") or not row.get("protocol_states")
            or not row.get("events") or not row.get("gate_index")):
        raise GateStateStoreError("clone_gate_state_schema_unavailable")
    return {"ready": True, "tables": [
                "clone_gate_states", "clone_gate_protocol_states", "clone_gate_events",
            ], "schema_creation": "not_performed"}


def verify_protocol_schema() -> dict:
    with database.application_read_only_connection() as conn:
        row = conn.execute(
            """SELECT to_regclass('clone_gate_protocol_states') AS protocol_states,
                      to_regclass('clone_gate_events') AS events,
                      to_regclass('clone_gate_events_gate_idx') AS gate_index"""
        ).fetchone()
    if (not row or not row.get("protocol_states") or not row.get("events")
            or not row.get("gate_index")):
        raise GateStateStoreError("clone_gate_protocol_schema_unavailable")
    return {"ready": True, "tables": [
                "clone_gate_protocol_states", "clone_gate_events",
            ], "schema_creation": "not_performed"}


def load_gate_states() -> dict[str, dict]:
    verify_schema()
    with database.application_read_only_connection() as conn:
        rows = conn.execute(
            "SELECT gate_id, state FROM clone_gate_states ORDER BY gate_id"
        ).fetchall()
    result = {}
    for row in rows:
        value = row.get("state")
        if isinstance(value, str):
            value = json.loads(value)
        if not isinstance(value, dict):
            raise GateStateStoreError("persisted_gate_state_invalid")
        result[row["gate_id"]] = value
    return result


def persist_event(event: dict, gate_state: dict | None = None) -> None:
    if not isinstance(event, dict) or not event.get("event_id") or not event.get("event"):
        raise GateStateStoreError("invalid_gate_event")
    try:
        event_id = str(uuid.UUID(str(event["event_id"])))
    except (ValueError, TypeError, AttributeError):
        raise GateStateStoreError("invalid_gate_event_id") from None
    event_type = event.get("event")
    actor = event.get("actor", "system")
    occurred_at = event.get("timestamp")
    details = event.get("details") or {}
    if not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 80:
        raise GateStateStoreError("invalid_gate_event_type")
    if not isinstance(actor, str) or not actor.strip():
        raise GateStateStoreError("invalid_gate_actor")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise GateStateStoreError("invalid_gate_event_timestamp")
    if not isinstance(details, dict):
        raise GateStateStoreError("invalid_gate_event_details")
    try:
        details_json = json.dumps(details, sort_keys=True, default=str)
    except (TypeError, ValueError):
        raise GateStateStoreError("invalid_gate_event_details") from None
    gate_id = None
    state_json = None
    if gate_state is not None:
        gate_id = gate_state.get("gate_id") if isinstance(gate_state, dict) else None
        state_value = gate_state.get("state") if isinstance(gate_state, dict) else None
        if (not isinstance(gate_id, str) or not gate_id.strip() or len(gate_id) > 80
                or state_value not in {"NORMAL_OPERATIONAL", "OPEN", "CLOSED"}):
            raise GateStateStoreError("invalid_gate_state")
        for flag in ("override_active", "interlocks_verified"):
            if flag in gate_state and not isinstance(gate_state[flag], bool):
                raise GateStateStoreError("invalid_gate_state")
        try:
            state_json = json.dumps(gate_state, sort_keys=True, default=str)
        except (TypeError, ValueError):
            raise GateStateStoreError("invalid_gate_state") from None
    verify_schema()
    with database.connection() as conn:
        if gate_state is not None:
            conn.execute(
                """INSERT INTO clone_gate_states(gate_id,state,updated_at)
                   VALUES(%s,%s::jsonb,NOW())
                   ON CONFLICT(gate_id) DO UPDATE
                   SET state=EXCLUDED.state,updated_at=NOW()""",
                (gate_id, state_json),
            )
        conn.execute(
            """INSERT INTO clone_gate_events
               (event_id,gate_id,actor,event_type,details,occurred_at)
               VALUES(%s::uuid,%s,%s,%s,%s::jsonb,%s)""",
            (event_id, gate_id, actor[:120], event_type[:80], details_json, occurred_at),
        )


def load_protocol_gate_states() -> dict[str, dict]:
    """Load only the simulation protocol's observed-state records."""
    verify_protocol_schema()
    with database.application_read_only_connection() as conn:
        rows = conn.execute(
            "SELECT gate_id, state FROM clone_gate_protocol_states ORDER BY gate_id"
        ).fetchall()
    result = {}
    for row in rows:
        value = row.get("state")
        if isinstance(value, str):
            value = json.loads(value)
        if not isinstance(value, dict):
            raise GateStateStoreError("persisted_protocol_gate_state_invalid")
        result[row["gate_id"]] = value
    return result


def persist_protocol_event(event: dict, gate_state: dict | None = None) -> None:
    """Persist simulation-protocol state separately from physical adapter state."""
    if not isinstance(event, dict) or not event.get("event_id") or not event.get("event"):
        raise GateStateStoreError("invalid_gate_event")
    try:
        event_id = str(uuid.UUID(str(event["event_id"])))
    except (ValueError, TypeError, AttributeError):
        raise GateStateStoreError("invalid_gate_event_id") from None
    event_type = event.get("event")
    actor = event.get("actor", "system")
    occurred_at = event.get("timestamp")
    details = event.get("details") or {}
    if not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 80:
        raise GateStateStoreError("invalid_gate_event_type")
    if not isinstance(actor, str) or not actor.strip():
        raise GateStateStoreError("invalid_gate_actor")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise GateStateStoreError("invalid_gate_event_timestamp")
    if not isinstance(details, dict):
        raise GateStateStoreError("invalid_gate_event_details")
    gate_id = None
    state_json = None
    if gate_state is not None:
        gate_id = gate_state.get("gate_id") if isinstance(gate_state, dict) else None
        observed = gate_state.get("observed_state") if isinstance(gate_state, dict) else None
        if (not isinstance(gate_id, str) or not gate_id.strip() or len(gate_id) > 80
                or observed not in {"UNKNOWN", "OPEN", "CLOSED"}):
            raise GateStateStoreError("invalid_protocol_gate_state")
        for flag in ("override_active", "interlocks_verified"):
            if flag in gate_state and not isinstance(gate_state[flag], bool):
                raise GateStateStoreError("invalid_protocol_gate_state")
        state_json = json.dumps(gate_state, sort_keys=True, default=str)
    details_json = json.dumps(details, sort_keys=True, default=str)
    verify_protocol_schema()
    with database.connection() as conn:
        if gate_state is not None:
            conn.execute(
                """INSERT INTO clone_gate_protocol_states(gate_id,state,updated_at)
                   VALUES(%s,%s::jsonb,NOW())
                   ON CONFLICT(gate_id) DO UPDATE
                   SET state=EXCLUDED.state,updated_at=NOW()""",
                (gate_id, state_json),
            )
        conn.execute(
            """INSERT INTO clone_gate_events
               (event_id,gate_id,actor,event_type,details,occurred_at)
               VALUES(%s::uuid,%s,%s,%s,%s::jsonb,%s)""",
            (event_id, gate_id, actor[:120], event_type[:80], details_json, occurred_at),
        )


class ProtocolGateStateStore:
    """Namespace adapter used only by GateControlProtocol."""

    def load_gate_states(self) -> dict[str, dict]:
        return load_protocol_gate_states()

    def persist_event(self, event: dict, gate_state: dict | None = None) -> None:
        persist_protocol_event(event, gate_state)


protocol_store = ProtocolGateStateStore()
