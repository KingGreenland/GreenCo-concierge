"""Company-scoped Concierge federation contracts and transport envelopes.

This module validates business identity and bounded handoffs. The signed HTTPS
connector and durable worker live in separate modules. No message response is
executed, no money moves, and no machine command is permitted.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
import uuid
from typing import Any

MAX_NAME = 80
MAX_REF = 160
ALLOWED_ROLES = {"company_concierge", "production_coordinator", "billing_coordinator"}
ALLOWED_HANDOFFS = {"capability_query", "production_opportunity", "quote_request",
                    "material_forecast", "production_status", "billing_statement"}
ALLOWED_STATES = {"proposed", "accepted", "declined", "in_progress", "completed", "on_hold"}


class FederationError(ValueError):
    pass


class FederationPermissionError(PermissionError):
    pass


def _clean(value: Any, field: str, limit: int = MAX_REF) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise FederationError(f"{field} must be non-empty text within the allowed length.")
    value = value.strip()
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise FederationError(f"{field} contains unsupported control characters.")
    return value


def _company_id(value: Any) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise FederationError("company_id must be a valid company UUID.") from None


def concierge_id_for_company(company_id: str) -> str:
    return "bizconcierge-" + _company_id(company_id)


def register_business_concierge(payload: dict[str, Any], *, company_admin_approved: bool) -> dict[str, Any]:
    """Create a normalized registration proposal for a company's own named concierge."""
    if company_admin_approved is not True:
        raise FederationPermissionError("A company administrator must approve its concierge registration.")
    if not isinstance(payload, dict):
        raise FederationError("Registration must be an object.")
    company_id = _company_id(payload.get("company_id"))
    display_name = _clean(payload.get("display_name"), "display_name", MAX_NAME)
    endpoint_id = _clean(payload.get("endpoint_id"), "endpoint_id")
    roles = payload.get("roles", ["company_concierge"])
    if not isinstance(roles, list) or not roles or any(not isinstance(role, str) or role not in ALLOWED_ROLES for role in roles):
        raise FederationError("Concierge roles must be selected from the supported role list.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{2,159}", endpoint_id):
        raise FederationError("endpoint_id must be a safe logical connector identifier.")
    return {
        "company_id": company_id,
        "concierge_id": concierge_id_for_company(company_id),
        "display_name": display_name,
        "endpoint_id": endpoint_id,
        "roles": list(dict.fromkeys(roles)),
        "authority": "company_scoped",
        "registration_status": "pending_secure_connector",
        "central_matrix_access": "approved_handoff_envelopes_only",
        "tenant_data_isolation": True,
        "registered_at": datetime.now(timezone.utc).isoformat(),
    }


def build_handoff(*, company_id: str, concierge_id: str, handoff_type: str,
                  reference_id: str, payload_summary: str,
                  requested_action: str, requires_company_approval: bool = True) -> dict[str, Any]:
    """Build a bounded auditable handoff for the signed transport worker."""
    company_id = _company_id(company_id)
    if concierge_id != concierge_id_for_company(company_id):
        raise FederationPermissionError("Concierge identity does not match the company UUID.")
    reference_id = _clean(reference_id, "reference_id")
    payload_summary = _clean(payload_summary, "payload_summary", 1200)
    requested_action = _clean(requested_action, "requested_action", 300)
    if not isinstance(handoff_type, str) or handoff_type not in ALLOWED_HANDOFFS:
        raise FederationError("Unsupported handoff type.")
    if type(requires_company_approval) is not bool:
        raise FederationError("Company approval requirement must be a boolean.")
    return {
        "handoff_id": "handoff-" + uuid.uuid4().hex,
        "message_id": str(uuid.uuid4()),
        "company_id": company_id,
        "recipient_concierge_id": concierge_id,
        "handoff_type": handoff_type,
        "reference_id": reference_id,
        "summary": payload_summary,
        "requested_action": requested_action,
        "status": "awaiting_business_concierge",
        "company_approval_required": requires_company_approval,
        "approval_status": "pending" if requires_company_approval else "not_required",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "audit": {"origin": "central_matrix", "machine_commands_included": False,
                  "payment_instructions_included": False},
    }


def to_transport_message(handoff: dict[str, Any]) -> dict[str, Any]:
    """Convert a validated handoff to the allow-listed signed-connector payload."""
    if not isinstance(handoff, dict):
        raise FederationError("Handoff must be an object.")
    company_id = _company_id(handoff.get("company_id"))
    concierge_id = concierge_id_for_company(company_id)
    if handoff.get("recipient_concierge_id") != concierge_id:
        raise FederationPermissionError("Handoff recipient does not match the company identity.")
    handoff_type = handoff.get("handoff_type")
    if not isinstance(handoff_type, str) or handoff_type not in ALLOWED_HANDOFFS:
        raise FederationError("Unsupported handoff type.")
    try:
        message_id = str(uuid.UUID(str(handoff.get("message_id"))))
    except (ValueError, TypeError, AttributeError):
        raise FederationError("Handoff message_id must be a UUID.") from None
    return {
        "message_id": message_id,
        "message_type": handoff_type,
        "reference_id": _clean(handoff.get("reference_id"), "reference_id"),
        "summary": _clean(handoff.get("summary"), "summary", 1200),
        "requested_action": _clean(handoff.get("requested_action"), "requested_action", 300),
        "created_at": _clean(handoff.get("created_at"), "created_at", 40),
    }


def validate_handoff_response(handoff: dict[str, Any], response: dict[str, Any],
                              *, authenticated_business_concierge: bool) -> dict[str, Any]:
    """Validate a response from the authenticated company concierge; never execute it."""
    if not authenticated_business_concierge:
        raise FederationPermissionError("Only the authenticated recipient business concierge may respond.")
    if not isinstance(handoff, dict) or not isinstance(response, dict):
        raise FederationError("Handoff and response must be objects.")
    company_id = _company_id(handoff.get("company_id"))
    if response.get("handoff_id") != handoff.get("handoff_id"):
        raise FederationError("Response does not match the originating handoff.")
    if _company_id(response.get("company_id")) != company_id:
        raise FederationPermissionError("A business concierge cannot respond for another company.")
    if handoff.get("recipient_concierge_id") != concierge_id_for_company(company_id):
        raise FederationPermissionError("Handoff recipient does not match the company identity.")
    state = response.get("status")
    if not isinstance(state, str) or state not in ALLOWED_STATES:
        raise FederationError("Unsupported handoff response status.")
    note = response.get("note", "")
    if not isinstance(note, str) or len(note) > 1200:
        raise FederationError("Response note exceeds the allowed limit.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in note):
        raise FederationError("Response note contains unsupported control characters.")
    approval = response.get("company_approval")
    if approval is not None and type(approval) is not bool:
        raise FederationError("Company approval must be true, false or omitted.")
    return {
        "handoff_id": handoff["handoff_id"],
        "company_id": company_id,
        "responding_concierge_id": handoff["recipient_concierge_id"],
        "status": state,
        "note": note.strip(),
        "approval_status": "approved" if approval is True else
                           ("declined" if approval is False else "pending"),
        "machine_action_executed": False,
        "payment_executed": False,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }


def capability_report() -> dict[str, Any]:
    return {
        "feature": "federated_business_concierge_matrices",
        "business_owned_named_concierge": True,
        "central_matrix_role": "coordinate_audited_company_scoped_handoffs",
        "company_matrix_role": "local_operations_billing_and_production_coordination",
        "tenant_isolation": "persisted_business_matrix_foundation_in_staged_candidate",
        "handoff_contract": "validated_company_uuid_and_signed_transport_payload",
        "secure_remote_transport": "signed_connector_and_worker_source_present_but_not_live_paired",
        "authentication": "company credential pairing required",
        "billing_ledger_and_settlement": "not_connected",
        "automatic_payment": False,
        "machine_dispatch": False,
        "company_approval_required_for_commitments": True,
        "status": "staged_contract_tenant_and_transport_foundation_not_live",
    }
