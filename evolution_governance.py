"""Governed self-evolution proposal validation for GreenCo.

This module creates reviewable improvement proposals. It does not persist them,
modify source code, run generated code, change controls, or deploy releases.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import re
from typing import Any

MAX_TEXT = 4000
MAX_EVIDENCE = 20
SENSITIVE_AREAS = {
    "authentication", "authorization", "permissions", "security", "privacy",
    "moderation", "finance", "payments", "legal", "intellectual_property",
    "data_retention", "secrets", "production_release", "safety",
    "security_policy", "payment_controls", "financial_controls",
    "privacy_controls", "production_deployment", "legal_release_gates",
}
VALID_RISKS = {"low", "medium", "high", "critical"}
VALID_STATUSES = {"proposed", "approved", "rejected", "staged", "released", "rolled_back"}
RESTRICTED_VALUE = re.compile(r"(?i)-----BEGIN .*PRIVATE KEY-----|\b(api[_ -]?key|access[_ -]?token|password|secret)\s*[:=]\s*\S+|\bsk_(?:live|test)_[A-Za-z0-9]{8,}\b|\bAKIA[0-9A-Z]{16}\b")


class EvolutionProposalError(ValueError):
    """Raised when an evolution proposal is incomplete or invalid."""


@dataclass(frozen=True)
class EvolutionProposal:
    title: str
    problem: str
    proposed_change: str
    evidence: tuple[str, ...]
    affected_areas: tuple[str, ...]
    risk_level: str
    author: str
    reversible: bool
    tests_required: tuple[str, ...]
    rollback_plan: str
    human_approval_required: bool
    status: str
    created_at: str


def _text(value: Any, field: str, maximum: int = MAX_TEXT) -> str:
    if not isinstance(value, str):
        raise EvolutionProposalError(field + " must be text.")
    cleaned = value.strip()
    if not cleaned:
        raise EvolutionProposalError(field + " is required.")
    if len(cleaned) > maximum:
        raise EvolutionProposalError(field + " is too long.")
    if RESTRICTED_VALUE.search(cleaned):
        raise EvolutionProposalError(field + " appears to contain a credential; remove it.")
    return cleaned


def _string_list(value: Any, field: str, maximum_items: int = MAX_EVIDENCE) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or not value:
        raise EvolutionProposalError(field + " must be a non-empty list.")
    cleaned = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise EvolutionProposalError(field + " must contain non-empty text values.")
        item = item.strip()
        if len(item) > 500:
            raise EvolutionProposalError("Each " + field + " item must be 500 characters or fewer.")
        if field != "affected_areas" and RESTRICTED_VALUE.search(item):
            raise EvolutionProposalError(field + " appears to contain a credential; remove it.")
        cleaned.append(item)
    if len(cleaned) > maximum_items:
        raise EvolutionProposalError(field + " contains too many items.")
    return tuple(dict.fromkeys(cleaned))


def build_proposal(payload: dict[str, Any], now: datetime | None = None) -> EvolutionProposal:
    """Validate a proposal and derive approval requirements from its impact."""
    if not isinstance(payload, dict):
        raise EvolutionProposalError("A proposal must be an object.")
    title = _text(payload.get("title"), "title", 160)
    problem = _text(payload.get("problem"), "problem")
    proposed_change = _text(payload.get("proposed_change"), "proposed_change")
    author = _text(payload.get("author"), "author", 180)
    rollback_plan = _text(payload.get("rollback_plan"), "rollback_plan")
    evidence = _string_list(payload.get("evidence"), "evidence")
    areas = tuple(x.casefold().replace("-", "_").replace(" ", "_") for x in
                  _string_list(payload.get("affected_areas"), "affected_areas", 30))
    risk = payload.get("risk_level")
    if not isinstance(risk, str) or risk not in VALID_RISKS:
        raise EvolutionProposalError("risk_level must be low, medium, high, or critical.")
    reversible = payload.get("reversible")
    if not isinstance(reversible, bool):
        raise EvolutionProposalError("reversible must be true or false.")
    tests = _string_list(payload.get("tests_required"), "tests_required", 30)
    sensitive = bool(set(areas) & SENSITIVE_AREAS)
    approval_required = sensitive or risk != "low" or not reversible
    if now is not None and (
        not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None
    ):
        raise EvolutionProposalError("now must be a timezone-aware datetime.")
    timestamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    return EvolutionProposal(
        title=title, problem=problem, proposed_change=proposed_change,
        evidence=evidence, affected_areas=areas, risk_level=risk, author=author,
        reversible=reversible, tests_required=tests, rollback_plan=rollback_plan,
        human_approval_required=approval_required, status="proposed",
        created_at=timestamp,
    )


def approval_decision(proposal: EvolutionProposal, actor: str, approved: bool,
                      tests_passed: bool, rationale: str) -> dict[str, Any]:
    """Require a distinct human approver and passing tests before approval."""
    if not isinstance(proposal, EvolutionProposal):
        raise EvolutionProposalError("proposal must be a validated EvolutionProposal.")
    actor = _text(actor, "actor", 180)
    rationale = _text(rationale, "rationale", 2000)
    if actor.casefold() == proposal.author.casefold():
        raise EvolutionProposalError("The proposal author cannot approve their own proposal.")
    if not isinstance(approved, bool) or not isinstance(tests_passed, bool):
        raise EvolutionProposalError("Approval and test results must be boolean.")
    if approved and not tests_passed:
        raise EvolutionProposalError("A proposal cannot be approved until all required tests pass.")
    if proposal.status != "proposed":
        raise EvolutionProposalError("Only proposed items can receive an initial decision.")
    return {
        "status": "approved" if approved else "rejected",
        "approver": actor,
        "rationale": rationale,
        "tests_passed": tests_passed,
        "human_approval_recorded": True,
    }


def canary_eligibility(proposal: EvolutionProposal, *, tests_passed: bool,
                       monitoring_ready: bool, rollback_verified: bool,
                       owner_pre_authorized: bool) -> dict[str, Any]:
    """Only low-risk, reversible, pre-authorized changes can qualify for canary."""
    if not isinstance(proposal, EvolutionProposal):
        raise EvolutionProposalError("proposal must be a validated EvolutionProposal.")
    flags = {
        "tests_passed": tests_passed,
        "monitoring_ready": monitoring_ready,
        "rollback_verified": rollback_verified,
        "owner_pre_authorized": owner_pre_authorized,
    }
    if any(not isinstance(value, bool) for value in flags.values()):
        raise EvolutionProposalError("Canary eligibility controls must all be boolean.")
    reasons = []
    if proposal.status != "approved":
        reasons.append("A separate human approval is required")
    if proposal.human_approval_required:
        reasons.append("This change requires explicit human approval and cannot be auto-released")
    if proposal.risk_level != "low":
        reasons.append("Only low-risk changes may qualify")
    if not proposal.reversible:
        reasons.append("The change must be reversible")
    if not tests_passed:
        reasons.append("Required tests have not passed")
    if not monitoring_ready:
        reasons.append("Release monitoring is not ready")
    if not rollback_verified:
        reasons.append("Rollback has not been verified")
    if not owner_pre_authorized:
        reasons.append("Owner pre-authorization is absent")
    return {"eligible": not reasons, "reasons": reasons}


def proposal_dict(proposal: EvolutionProposal) -> dict[str, Any]:
    """Return a JSON-serializable representation for a future API/UI."""
    return asdict(proposal)
