"""Federated business concierge matrix contracts.

Each participating company operates its own named concierge matrix. GreenCo's
central matrix coordinates through that company-level endpoint; it is not a
direct controller of the company's machines, employees, or financial accounts.

This beta defines validated handoff envelopes only. It does not persist tenant
registrations, authenticate remote endpoints, transmit messages, invoice, or
move money. Those require separate identity, transport, ledger and approval work.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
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
    return value.strip()


def register_business_concierge(payload: dict[str, Any], *, company_admin_approved: bool) -> dict[str, Any]:
    """Create a normalized registration proposal for a company's own named concierge."""
    if not company_admin_approved:
        raise FederationPermissionError("A company administrator must approve its concierge registration.")
    if not isinstance(payload, dict):
        raise FederationError("Registration must be an object.")
    company_id = _clean(payload.get("company_id"), "company_id")
    display_name = _clean(payload.get("display_name"), "display_name", MAX_NAME)
    endpoint_id = _clean(payload.get("endpoint_id"), "endpoint_id")
    roles = payload.get("roles", ["company_concierge"])
    if not isinstance(roles, list) or not roles or any(role not in ALLOWED_ROLES for role in roles):
        raise FederationError("Concierge roles must be selected from the supported role list.")
    # An endpoint identifier is a logical connector reference, not a URL to fetch.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{2,159}", endpoint_id):
        raise FederationError("endpoint_id must be a safe logical connector identifier.")
    return {
        "company_id": company_id,
        "concierge_id": "bizconcierge-" + re.sub(r"[^a-z0-9]+", "-", company_id.lower()).strip("-"),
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
    """Build a bounded auditable message for central↔business matrix coordination."""
    company_id = _clean(company_id, "company_id")
    concierge_id = _clean(concierge_id, "concierge_id")
    reference_id = _clean(reference_id, "reference_id")
    payload_summary = _clean(payload_summary, "payload_summary", 1200)
    requested_action = _clean(requested_action, "requested_action", 300)
    if handoff_type not in ALLOWED_HANDOFFS:
        raise FederationError("Unsupported handoff type.")
    return {
        "handoff_id": "handoff-" + __import__("uuid").uuid4().hex,
        "company_id": company_id,
        "recipient_concierge_id": concierge_id,
        "handoff_type": handoff_type,
        "reference_id": reference_id,
        "summary": payload_summary,
        "requested_action": requested_action,
        "status": "awaiting_business_concierge",
        "company_approval_required": bool(requires_company_approval),
        "approval_status": "pending" if requires_company_approval else "not_required",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "audit": {"origin": "central_matrix", "machine_commands_included": False,
                  "payment_instructions_included": False},
    }


def validate_handoff_response(handoff: dict[str, Any], response: dict[str, Any],
                              *, authenticated_business_concierge: bool) -> dict[str, Any]:
    """Validate a response from the authenticated company concierge; never execute it."""
    if not authenticated_business_concierge:
        raise FederationPermissionError("Only the authenticated recipient business concierge may respond.")
    if not isinstance(handoff, dict) or not isinstance(response, dict):
        raise FederationError("Handoff and response must be objects.")
    if response.get("handoff_id") != handoff.get("handoff_id"):
        raise FederationError("Response does not match the originating handoff.")
    if response.get("company_id") != handoff.get("company_id"):
        raise FederationPermissionError("A business concierge cannot respond for another company.")
    state = response.get("status")
    if state not in ALLOWED_STATES:
        raise FederationError("Unsupported handoff response status.")
    note = response.get("note", "")
    if not isinstance(note, str) or len(note) > 1200:
        raise FederationError("Response note exceeds the allowed limit.")
    return {
        "handoff_id": handoff["handoff_id"],
        "company_id": handoff["company_id"],
        "responding_concierge_id": handoff["recipient_concierge_id"],
        "status": state,
        "note": note.strip(),
        "approval_status": "approved" if response.get("company_approval") is True else
                           ("declined" if response.get("company_approval") is False else "pending"),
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
        "tenant_isolation": "contract_defined_not_yet_persisted",
        "secure_remote_transport": "not_connected",
        "authentication": "not_connected",
        "billing_ledger_and_settlement": "not_connected",
        "automatic_payment": False,
        "machine_dispatch": False,
        "company_approval_required_for_commitments": True,
        "status": "contract_and_validation_foundation",
    }
