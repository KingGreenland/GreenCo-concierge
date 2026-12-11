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


def _member(member_id: str):
    try:
        normalized = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError):
        raise ConciergeStationError("valid_member_id_required") from None
    import member_accounts
    member_accounts.initialize()
    if not member_accounts.get_member(normalized):
        raise ConciergeStationError("member_not_found")
    return normalized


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
        import member_commercial
        import member_identity
        member_commercial.initialize()
        member_identity.initialize()
        result["licensing"] = {
            "available": True,
            "member_loaded": True,
            "member_id": target,
            "licenses": member_commercial.list_licenses(target),
            "billing_events": member_commercial.list_commercial_events(target),
            "identity_events": member_identity.list_events(target),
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
        member_commercial.initialize()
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
        member_commercial.initialize()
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
