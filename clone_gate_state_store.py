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
                      to_regclass('clone_gate_events') AS events,
                      to_regclass('clone_gate_events_gate_idx') AS gate_index"""
        ).fetchone()
    if not row or not row.get("states") or not row.get("events") or not row.get("gate_index"):
        raise GateStateStoreError("clone_gate_state_schema_unavailable")
    return {"ready": True, "tables": ["clone_gate_states", "clone_gate_events"],
            "schema_creation": "not_performed"}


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
    gate_id = gate_state.get("gate_id") if isinstance(gate_state, dict) else None
    if gate_state is not None and (not isinstance(gate_id, str) or not gate_id):
        raise GateStateStoreError("invalid_gate_state")
    verify_schema()
    with database.connection() as conn:
        if gate_state is not None:
            conn.execute(
                """INSERT INTO clone_gate_states(gate_id,state,updated_at)
                   VALUES(%s,%s::jsonb,NOW())
                   ON CONFLICT(gate_id) DO UPDATE
                   SET state=EXCLUDED.state,updated_at=NOW()""",
                (gate_id, json.dumps(gate_state, sort_keys=True, default=str)),
            )
        conn.execute(
            """INSERT INTO clone_gate_events
               (event_id,gate_id,actor,event_type,details,occurred_at)
               VALUES(%s::uuid,%s,%s,%s,%s::jsonb,%s)""",
            (str(uuid.UUID(str(event["event_id"]))), gate_id,
             str(event.get("actor", "system"))[:120],
             str(event["event"])[:80],
             json.dumps(event.get("details") or {}, sort_keys=True, default=str),
             event.get("timestamp")),
        )
