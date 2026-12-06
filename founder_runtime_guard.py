"""Founder-controlled runtime hold for GreenCo.

The database state is fail-closed: missing/uninitialized control state means HOLD.
Only an authenticated application session whose email exactly matches
GREENCO_FOUNDER_EMAIL may change state. The emergency phrases are confirmation
text, never credentials. Retirement is a non-destructive hold request.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone

import database

class FounderControlError(PermissionError):
    """Founder authorization or control-state transition was rejected."""

class FounderHoldError(RuntimeError):
    """Execution is blocked by the founder control state."""

VALID_STATES = {"hold", "running", "retirement_requested"}
HOLD_CONFIRMATION = "GREENCO: FOUNDER EMERGENCY STOP"
RETIREMENT_CONFIRMATION = "GREENCO: FOUNDER AUTHORIZED SYSTEM RETIREMENT"
RESUME_CONFIRMATION = "RESUME GREENCO"


def configured_founder_email() -> str:
    return os.environ.get("GREENCO_FOUNDER_EMAIL", "").strip().lower()


def is_founder(actor_email: str | None) -> bool:
    expected = configured_founder_email()
    supplied = (actor_email or "").strip().lower()
    return bool(expected and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", expected)
                and supplied and supplied == expected)


def ensure_schema() -> None:
    database.initialize_once()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_founder_runtime_control (
                singleton BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (singleton),
                control_state VARCHAR(32) NOT NULL
                    CHECK (control_state IN ('hold','running','retirement_requested')),
                reason TEXT NOT NULL DEFAULT 'Fail-closed initial state',
                updated_by VARCHAR(254) NOT NULL DEFAULT 'system',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            INSERT INTO greenco_founder_runtime_control
                (singleton, control_state, reason, updated_by)
            VALUES (TRUE, 'hold', 'Fail-closed initial state; founder approval required', 'system')
            ON CONFLICT (singleton) DO NOTHING
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_founder_runtime_audit (
                audit_id BIGSERIAL PRIMARY KEY,
                previous_state VARCHAR(32),
                new_state VARCHAR(32) NOT NULL,
                actor_email VARCHAR(254) NOT NULL,
                reason TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


def state_from_connection(conn) -> dict:
    """Read control state; absent table/row is interpreted as HOLD."""
    relation = conn.execute(
        "SELECT to_regclass('public.greenco_founder_runtime_control') AS relation"
    ).fetchone()
    if not relation or not relation.get("relation"):
        return {"control_state": "hold", "reason": "Founder control table is absent",
                "updated_by": "system", "updated_at": None}
    row = conn.execute("""
        SELECT control_state, reason, updated_by, updated_at
        FROM greenco_founder_runtime_control WHERE singleton = TRUE
    """).fetchone()
    if not row:
        return {"control_state": "hold", "reason": "Founder control row is absent",
                "updated_by": "system", "updated_at": None}
    return dict(row)


def execution_allowed(conn=None) -> bool:
    if conn is not None:
        return state_from_connection(conn).get("control_state") == "running"
    try:
        with database.connection() as connection:
            return state_from_connection(connection).get("control_state") == "running"
    except Exception:
        return False


def assert_execution_allowed(conn=None) -> None:
    if not execution_allowed(conn):
        raise FounderHoldError("Founder runtime control is HOLD or unavailable; execution is fail-closed.")


def get_status() -> dict:
    ensure_schema()
    with database.connection() as conn:
        state = state_from_connection(conn)
    return {
        "control_state": state["control_state"],
        "reason": state["reason"],
        "updated_by": state["updated_by"],
        "updated_at": state["updated_at"],
        "founder_identity_configured": bool(configured_founder_email()),
        "phrase_is_authentication": False,
        "execution_allowed": state["control_state"] == "running",
        "retirement_is_destructive": False,
    }


def set_control_state(target: str, actor_email: str, reason: str,
                      confirmation: str) -> dict:
    target = str(target or "").strip()
    if target not in VALID_STATES:
        raise FounderControlError("Unsupported founder control state.")
    if not is_founder(actor_email):
        raise FounderControlError("A verified session for GREENCO_FOUNDER_EMAIL is required.")
    reason = str(reason or "").strip()[:1000]
    if not reason:
        raise FounderControlError("A reason is required for the audit record.")
    if target == "hold" and confirmation != HOLD_CONFIRMATION:
        raise FounderControlError("Emergency hold requires the exact confirmation text.")
    if target == "running" and confirmation != RESUME_CONFIRMATION:
        raise FounderControlError("Resume requires the exact confirmation text.")
    if target == "retirement_requested" and confirmation != RETIREMENT_CONFIRMATION:
        raise FounderControlError("Retirement request requires the exact confirmation text.")
    ensure_schema()
    actor = actor_email.strip().lower()
    with database.connection() as conn:
        previous = state_from_connection(conn)
        if previous["control_state"] == "retirement_requested" and target != "retirement_requested":
            raise FounderControlError("Retirement request is terminal in this interface; manual recovery review is required.")
        conn.execute("""
            UPDATE greenco_founder_runtime_control
            SET control_state=%s, reason=%s, updated_by=%s, updated_at=NOW()
            WHERE singleton=TRUE
        """, (target, reason, actor))
        conn.execute("""
            INSERT INTO greenco_founder_runtime_audit
                (previous_state,new_state,actor_email,reason)
            VALUES (%s,%s,%s,%s)
        """, (previous["control_state"], target, actor, reason))
    return get_status()
