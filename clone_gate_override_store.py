"""Durable Clone-only three-state administrative gate overrides.

The owning subsystem must consult this store at its enforcement points. This
module never opens network egress and never bypasses subsystem preflights.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import database

STATES = {"NORMAL_OPERATIONAL", "OPEN", "CLOSED"}


class GateOverrideStoreError(RuntimeError):
    pass


def verify_schema() -> dict:
    with database.connection() as conn:
        row = conn.execute(
            """SELECT to_regclass('clone_gate_overrides') AS overrides,
                      to_regclass('clone_gate_override_events') AS events"""
        ).fetchone()
    if not row or not row.get("overrides") or not row.get("events"):
        raise GateOverrideStoreError("clone_gate_override_schema_unavailable")
    return {"ready": True, "tables": ["clone_gate_overrides", "clone_gate_override_events"]}


def _event(conn, *, gate_id: str, actor: str, event_type: str,
           previous_state: str | None, requested_state: str,
           approval_ref: str, details: dict | None = None) -> None:
    conn.execute(
        """INSERT INTO clone_gate_override_events
           (gate_id, actor, event_type, previous_state, requested_state,
            approval_ref, details)
           VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb)""",
        (gate_id, actor, event_type, previous_state, requested_state,
         approval_ref, json.dumps(details or {})),
    )


def _read_state_row(conn, gate_id: str):
    """Read and normalize one gate row under a single transaction lock."""
    row = conn.execute(
        "SELECT * FROM clone_gate_overrides WHERE gate_id=%s FOR UPDATE",
        (gate_id,),
    ).fetchone()
    if not row:
        return None, "NORMAL_OPERATIONAL"
    state = row["state"]
    expiry = row.get("expires_at")
    if state == "OPEN":
        if expiry is None:
            raise GateOverrideStoreError("open_override_expiry_missing")
        if expiry.tzinfo is None:
            raise GateOverrideStoreError("open_override_expiry_timezone_invalid")
        if expiry <= datetime.now(timezone.utc):
            conn.execute(
                """UPDATE clone_gate_overrides
                   SET state='NORMAL_OPERATIONAL', expires_at=NULL,
                       purpose='', revision=revision+1, updated_at=NOW()
                   WHERE gate_id=%s""",
                (gate_id,),
            )
            _event(
                conn, gate_id=gate_id, actor="clone-gate-expiry-worker",
                event_type="gate_override_expired", previous_state="OPEN",
                requested_state="NORMAL_OPERATIONAL",
                approval_ref=row["approval_ref"],
                details={"expiry": expiry.isoformat()},
            )
            row = conn.execute(
                "SELECT * FROM clone_gate_overrides WHERE gate_id=%s FOR UPDATE",
                (gate_id,),
            ).fetchone()
            if (
                not row
                or row.get("state") != "NORMAL_OPERATIONAL"
                or row.get("expires_at") is not None
            ):
                raise GateOverrideStoreError("expired_override_reset_readback_mismatch")
            state = row["state"]
    if state not in STATES:
        raise GateOverrideStoreError("persisted_gate_state_invalid")
    return row, state


def get_state(gate_id: str) -> str:
    if not isinstance(gate_id, str) or not gate_id.strip():
        raise GateOverrideStoreError("gate_id_required")
    with database.connection() as conn:
        _, state = _read_state_row(conn, gate_id)
        return state

def set_state(*, gate_id: str, state: str, actor: str, purpose: str,
              expires_at: str | None, approval_ref: str) -> dict:
    if state not in STATES:
        raise GateOverrideStoreError("unknown_gate_state")
    if not all(isinstance(v, str) and v.strip() for v in (gate_id, actor, approval_ref)):
        raise GateOverrideStoreError("gate_actor_and_approval_required")
    if len(gate_id) > 120 or len(actor) > 180 or len(approval_ref) > 180:
        raise GateOverrideStoreError("gate_override_field_too_long")
    if not isinstance(purpose, str) or len(purpose) > 500:
        raise GateOverrideStoreError("gate_override_purpose_invalid")
    if state == "OPEN":
        if not purpose.strip() or not isinstance(expires_at, str):
            raise GateOverrideStoreError("bounded_open_purpose_and_expiry_required")
        try:
            expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            raise GateOverrideStoreError("open_expiry_invalid") from None
        now = datetime.now(timezone.utc)
        if expiry.tzinfo is None or expiry <= now:
            raise GateOverrideStoreError("open_expiry_must_be_future_and_timezone_aware")
        if (expiry - now).total_seconds() > 1800:
            raise GateOverrideStoreError("open_expiry_exceeds_gate_limit")
    else:
        if expires_at is not None:
            raise GateOverrideStoreError("expiry_only_allowed_for_open")
        expiry = None
    verify_schema()
    with database.connection() as conn:
        # Serialize even the first insert for a gate; row locks cannot protect
        # a row that does not exist yet.
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (gate_id,))
        prior = conn.execute(
            "SELECT state FROM clone_gate_overrides WHERE gate_id=%s FOR UPDATE",
            (gate_id,),
        ).fetchone()
        previous = prior["state"] if prior else "NORMAL_OPERATIONAL"
        conn.execute(
            """INSERT INTO clone_gate_overrides
               (gate_id,state,actor,purpose,approval_ref,expires_at,revision,updated_at)
               VALUES (%s,%s,%s,%s,%s,%s,1,NOW())
               ON CONFLICT (gate_id) DO UPDATE SET
                 state=EXCLUDED.state, actor=EXCLUDED.actor, purpose=EXCLUDED.purpose,
                 approval_ref=EXCLUDED.approval_ref, expires_at=EXCLUDED.expires_at,
                 revision=clone_gate_overrides.revision+1, updated_at=NOW()""",
            (gate_id, state, actor, purpose.strip(), approval_ref, expiry),
        )
        _event(
            conn, gate_id=gate_id, actor=actor, event_type="gate_override_changed",
            previous_state=previous, requested_state=state,
            approval_ref=approval_ref, details={"purpose": purpose},
        )
        row = conn.execute(
            "SELECT state, revision FROM clone_gate_overrides WHERE gate_id=%s",
            (gate_id,),
        ).fetchone()
        # A successful SQL statement is not enough: only report success when
        # the committed-row readback matches the exact requested state.
        if not row or row.get("state") != state:
            raise GateOverrideStoreError("gate_override_readback_mismatch")
    return {"gate_id": gate_id, "state": row["state"], "previous_state": previous,
            "revision": row["revision"], "verified": True}



def record_event(event: str, details: dict, actor: str, correlation_id: str) -> None:
    """Persist the shared contract audit event in the same Clone gate ledger."""
    gate_id = details.get("gate_id") if isinstance(details, dict) else None
    requested_state = (details.get("requested_state") or details.get("resulting_state")) if isinstance(details, dict) else None
    previous_state = details.get("previous_state") if isinstance(details, dict) else None
    approval_ref = details.get("approval_ref", "contract-audit") if isinstance(details, dict) else "contract-audit"
    if not isinstance(gate_id, str) or not gate_id.strip():
        raise GateOverrideStoreError("gate_audit_gate_id_required")
    if not isinstance(requested_state, str) or requested_state not in STATES:
        raise GateOverrideStoreError("gate_audit_state_invalid")
    if not isinstance(approval_ref, str) or not approval_ref.strip():
        approval_ref = "contract-audit"
    verify_schema()
    with database.connection() as conn:
        _event(
            conn, gate_id=gate_id, actor=actor, event_type=event,
            previous_state=previous_state if previous_state in STATES else None,
            requested_state=requested_state, approval_ref=approval_ref,
            details={**details, "correlation_id": correlation_id},
        )


def status(gate_id: str) -> dict:
    if not isinstance(gate_id, str) or not gate_id.strip():
        raise GateOverrideStoreError("gate_id_required")
    verify_schema()
    # State and displayed metadata must come from the same locked row. A
    # second, later query could otherwise pair an old state with new metadata.
    with database.connection() as conn:
        row, state = _read_state_row(conn, gate_id)
        if not row:
            return {"gate_id": gate_id, "state": "NORMAL_OPERATIONAL",
                    "revision": 0, "persisted": True}
        return {"gate_id": gate_id, "state": state, "actor": row["actor"],
                "purpose": row["purpose"], "approval_ref": row["approval_ref"],
                "expires_at": row["expires_at"].isoformat() if row["expires_at"] else None,
                "revision": row["revision"], "persisted": True}
