"""Concierge Station orchestration facade for Clone gate and license workflows.

The Station coordinates owner requests but delegates enforcement to the existing
subsystem authorities. This module never writes around local authorization.
"""
from __future__ import annotations

import uuid

import owner_auth


class ConciergeStationError(ValueError):
    pass


def _authorize_owner(actor: str) -> str:
    if not isinstance(actor, str):
        raise PermissionError("configured_owner_required")
    normalized = actor.strip().lower()
    if not normalized or normalized not in owner_auth.allowed_emails():
        raise PermissionError("configured_owner_required")
    return normalized


def _verify_member_schemas(conn) -> None:
    """Read-only schema preflight; owner GET requests must never run DDL."""
    row = conn.execute("""
        SELECT to_regclass('member_accounts') AS member_accounts,
               to_regclass('member_licenses') AS member_licenses,
               to_regclass('member_commercial_events') AS member_commercial_events,
               to_regclass('member_identity_events') AS member_identity_events
    """).fetchone()
    required = (
        "member_accounts", "member_licenses",
        "member_commercial_events", "member_identity_events",
    )
    missing = [name for name in required if not row or not row.get(name)]
    if missing:
        raise ConciergeStationError(
            "member_commercial_schema_not_preprovisioned:" + ",".join(missing)
        )


def _member(member_id: str):
    try:
        normalized = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError):
        raise ConciergeStationError("valid_member_id_required") from None
    import database
    import librarian_connection_checker
    # Identity attestation precedes every member database read. The read-only
    # connector also requires the explicit protected-diagnostics owner gate.
    librarian_connection_checker.verify_clone_database_isolation()
    with database.read_only_connection() as conn:
        _verify_member_schemas(conn)
        row = conn.execute(
            "SELECT member_id::text AS member_id FROM member_accounts WHERE member_id=%s::uuid",
            (normalized,),
        ).fetchone()
    if not row:
        raise ConciergeStationError("member_not_found")
    return normalized


def _member_commercial_snapshot(member_id: str) -> dict:
    import database
    import librarian_connection_checker
    librarian_connection_checker.verify_clone_database_isolation()
    with database.read_only_connection() as conn:
        _verify_member_schemas(conn)
        licenses = conn.execute("""
            SELECT license_id::text AS license_id, license_code, product_ref,
                   CASE WHEN status='active' AND expires_at IS NOT NULL AND expires_at <= NOW()
                        THEN 'expired' ELSE status END AS status,
                   permissions, terms_version, agreement_ref, effective_at, expires_at
            FROM member_licenses WHERE member_id=%s::uuid
            ORDER BY created_at DESC
        """, (member_id,)).fetchall()
        commercial = conn.execute("""
            SELECT event_id::text AS event_id,event_type,source_type,source_ref,
                   license_id::text AS license_id,gross_amount_minor,
                   commission_base_minor,commission_amount_minor,currency,
                   billing_state,created_at
            FROM member_commercial_events WHERE member_id=%s::uuid
            ORDER BY created_at DESC LIMIT 50
        """, (member_id,)).fetchall()
        identity = conn.execute("""
            SELECT event_id::text AS event_id,event_type,resource_type,resource_ref,details,created_at
            FROM member_identity_events WHERE member_id=%s::uuid
            ORDER BY created_at DESC LIMIT 50
        """, (member_id,)).fetchall()
    return {
        "licenses": [{
            "license_id": row["license_id"], "license_code": row["license_code"],
            "product_ref": row["product_ref"], "status": row["status"],
            "permissions": row["permissions"] or [], "terms_version": row["terms_version"],
            "agreement_ref": row["agreement_ref"],
            "effective_at": row["effective_at"].isoformat() if row["effective_at"] else None,
            "expires_at": row["expires_at"].isoformat() if row["expires_at"] else None,
        } for row in licenses],
        "billing_events": [{
            "event_id": row["event_id"], "event_type": row["event_type"],
            "source_type": row["source_type"], "source_ref": row["source_ref"],
            "license_id": row["license_id"], "gross_amount_minor": int(row["gross_amount_minor"]),
            "commission_base_minor": int(row["commission_base_minor"]),
            "commission_amount_minor": int(row["commission_amount_minor"]),
            "currency": row["currency"], "billing_state": row["billing_state"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        } for row in commercial],
        "identity_events": [{
            "event_id": row["event_id"], "event_type": row["event_type"],
            "resource_type": row["resource_type"], "resource_ref": row["resource_ref"],
            "details": row["details"] or {},
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        } for row in identity],
    }


def status(*, actor: str, member_id: str | None = None) -> dict:
    """Return the station's Clone-only gate and optional member commercial view."""
    _authorize_owner(actor)
    import clone_gate_control_plane

    result = {
        "station": "greenco_concierge_station.v1",
        "scope": "isolated_clone_only",
        "master_controlled": False,
        "gate_control": clone_gate_control_plane.status(),
        "licensing": {"available": True, "member_loaded": False},
    }
    if member_id is not None:
        target = _member(member_id)
        snapshot = _member_commercial_snapshot(target)
        result["licensing"] = {
            "available": True,
            "member_loaded": True,
            "member_id": target,
            **snapshot,
            "payments_enabled": False,
            "payouts_enabled": False,
        }
    return result


def dispatch(*, actor: str, payload: dict) -> dict:
    """Dispatch one strict Station action and verify the authoritative read-back."""
    actor = _authorize_owner(actor)
    if not isinstance(payload, dict):
        raise ConciergeStationError("station_action_object_required")
    kind = payload.get("kind")

    if kind == "gate":
        allowed = {
            "kind", "gate_id", "action", "purpose", "session_id",
            "window_id", "duration_minutes", "reason",
        }
        if set(payload) - allowed or not {"kind", "gate_id", "action"}.issubset(payload):
            raise ConciergeStationError("unexpected_gate_action_fields")
        import clone_gate_control_plane
        result = clone_gate_control_plane.actuate(
            gate_id=payload["gate_id"],
            action=payload["action"],
            actor=actor,
            purpose=payload.get("purpose", ""),
            session_id=payload.get("session_id"),
            window_id=payload.get("window_id"),
            duration_minutes=payload.get("duration_minutes", 15),
            reason=payload.get("reason", "testing_window_complete"),
        )
        if not isinstance(result, dict) or result.get("verified") is not True:
            # Supervisor result uses a durable active/closed status and a
            # read-back contract; it may not use the Librarian's verified key.
            if payload["gate_id"] == "clone_internal_test_window":
                if not isinstance(result, dict) or result.get("status") not in {"active", "closed", "closed_and_restored"}:
                    raise ConciergeStationError("gate_state_readback_not_verified")
            else:
                raise ConciergeStationError("gate_state_readback_not_verified")
        return {"kind": "gate", "actor": actor, "result": result}

    if kind == "gate_state":
        allowed = {"kind", "gate_id", "state", "purpose", "expires_at", "approval_ref"}
        required = {"kind", "gate_id", "state", "approval_ref"}
        if set(payload) - allowed or not required.issubset(payload):
            raise ConciergeStationError("gate_state_fields_required")
        import concierge_gate_contract
        result = concierge_gate_contract.set_gate_state(
            gate_id=payload["gate_id"],
            state=payload["state"],
            actor=actor,
            purpose=payload.get("purpose", ""),
            expires_at=payload.get("expires_at"),
            approval_ref=payload["approval_ref"],
        )
        if not isinstance(result, dict) or result.get("verified") is not True:
            raise ConciergeStationError("gate_state_readback_not_verified")
        return {"kind": "gate_state", "actor": actor, "result": result}

    if kind == "license_grant":
        allowed = {
            "kind", "member_id", "license_code", "permissions", "approval_ref",
            "product_ref", "terms_version", "agreement_ref", "expires_at",
        }
        if set(payload) - allowed or not {
            "kind", "member_id", "license_code", "permissions", "approval_ref",
            "terms_version", "agreement_ref",
        }.issubset(payload):
            raise ConciergeStationError("license_grant_fields_required")
        target = _member(payload["member_id"])
        import member_commercial
        license_id = member_commercial.grant_license(
            target,
            payload["license_code"],
            payload["permissions"],
            actor,
            payload["approval_ref"],
            payload.get("product_ref"),
            payload["terms_version"],
            payload["agreement_ref"],
            payload.get("expires_at"),
        )
        record = next(
            (item for item in member_commercial.list_licenses(target)
             if item["license_id"] == license_id),
            None,
        )
        if not record or record.get("status") != "active":
            raise ConciergeStationError("license_assignment_readback_failed")
        return {"kind": "license_grant", "assigned": True, "license": record}

    if kind == "license_status":
        allowed = {"kind", "member_id", "license_id", "status", "approval_ref"}
        if set(payload) - allowed or not allowed.issubset(payload):
            raise ConciergeStationError("license_status_fields_required")
        target = _member(payload["member_id"])
        import member_commercial
        changed = member_commercial.change_license_status(
            target, payload["license_id"], payload["status"], actor, payload["approval_ref"],
        )
        if not changed:
            raise ConciergeStationError("license_not_found")
        record = next(
            (item for item in member_commercial.list_licenses(target)
             if item["license_id"] == str(uuid.UUID(str(payload["license_id"])))),
            None,
        )
        if not record or record.get("status") != payload["status"]:
            raise ConciergeStationError("license_status_readback_failed")
        return {"kind": "license_status", "updated": True, "license": record}

    raise ConciergeStationError("station_action_not_allowed")
