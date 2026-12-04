"""Governed self-improvement loop for the GreenCo coding agent.

This module turns bounded, non-sensitive task outcomes into capability-gap signals
and reviewable improvement proposals. Every code-change proposal is validated by
the shared evolution-governance policy. It never deploys, publishes, changes
permissions, spends money or executes generated code.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
import re
import uuid

import evolution_governance

MAX_TEXT = 1200
MAX_SIGNALS = 200
ALLOWED_OUTCOMES = {"completed", "partial", "blocked", "failed"}
ALLOWED_DOMAINS = {
    "general", "game_creation", "platform_adaptation", "code_generation",
    "testing", "research", "media_creation", "collaboration", "marketplace",
    "integrations", "deployment", "documentation",
}
RESTRICTED_TERMS = re.compile(
    r"(?i)(password|api[_ -]?key|secret|token|private key|bank account|"
    r"credit card|ssn|social security|medical record)"
)
PROTECTED_AREAS = {
    "authentication", "authorization", "permissions", "security_policy",
    "payment_controls", "financial_controls", "secrets", "privacy_controls",
    "production_deployment", "legal_release_gates",
}
_signals = []
_proposals = {}
_governance_proposals = {}


class EvolutionRequestError(ValueError):
    pass


def _text(value, field, limit=MAX_TEXT):
    if not isinstance(value, str):
        raise EvolutionRequestError(f"{field} must be text")
    value = value.strip()
    if not value or len(value) > limit:
        raise EvolutionRequestError(f"{field} must contain 1 to {limit} characters")
    if RESTRICTED_TERMS.search(value):
        raise EvolutionRequestError(f"{field} appears to contain sensitive information; remove it")
    return value


def record_outcome(payload):
    """Record a minimal learning signal; raw prompts, code and personal data are not accepted."""
    if not isinstance(payload, dict):
        raise EvolutionRequestError("A learning event object is required")
    outcome = payload.get("outcome")
    domain = payload.get("domain", "general")
    if outcome not in ALLOWED_OUTCOMES:
        raise EvolutionRequestError("Unsupported task outcome")
    if domain not in ALLOWED_DOMAINS:
        raise EvolutionRequestError("Unsupported capability domain")
    signal = {
        "id": uuid.uuid4().hex,
        "domain": domain,
        "outcome": outcome,
        "issue": _text(payload.get("issue"), "issue", 400),
        "lesson": _text(payload.get("lesson"), "lesson", 400),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _signals.append(signal)
    del _signals[:-MAX_SIGNALS]
    return {"recorded": True, "signal_id": signal["id"], "retention": "process_memory_only",
            "notice": "This prototype does not persist learning events across restarts."}


def capability_report():
    counts = Counter((s["domain"], s["outcome"]) for s in _signals)
    domains = sorted({s["domain"] for s in _signals} | {"general"})
    report = []
    for domain in domains:
        completed = counts[(domain, "completed")]
        partial = counts[(domain, "partial")]
        blocked = counts[(domain, "blocked")]
        failed = counts[(domain, "failed")]
        total = completed + partial + blocked + failed
        if total:
            gap_score = round((failed * 3 + blocked * 2 + partial) / (total * 3), 3)
        else:
            gap_score = 0.0
        report.append({"domain": domain, "observations": total, "completed": completed,
                       "partial": partial, "blocked": blocked, "failed": failed,
                       "gap_score": gap_score})
    return {
        "status": "learning_signals_available" if _signals else "awaiting_learning_signals",
        "signals_in_memory": len(_signals), "persistence": False,
        "model_training": False, "domains": report,
        "governance": "shared_evolution_policy_enforced",
        "owner_approval_for_isolated_build": True,
        "tests_required_before_approval": True,
        "deployment_authorized_by_this_agent": False,
        "automatic_canary_release": False,
    }


def propose_improvement(payload):
    """Create a governed proposal; evidence, tests and rollback are mandatory."""
    if not isinstance(payload, dict):
        raise EvolutionRequestError("An improvement proposal object is required")
    domain = payload.get("domain", "general")
    if domain not in ALLOWED_DOMAINS:
        raise EvolutionRequestError("Unsupported capability domain")
    title = _text(payload.get("title"), "title", 140)
    rationale = _text(payload.get("rationale"), "rationale", 800)
    change = _text(payload.get("proposed_change"), "proposed_change", 1200)
    protected = payload.get("protected_areas", [])
    if not isinstance(protected, list) or any(not isinstance(x, str) for x in protected):
        raise EvolutionRequestError("protected_areas must be a list of labels")
    affected = payload.get("affected_areas", [domain])
    if not isinstance(affected, list) or any(not isinstance(x, str) for x in affected):
        raise EvolutionRequestError("affected_areas must be a list of labels")
    affected = list(dict.fromkeys(affected + protected))
    blocked_areas = sorted(set(protected) & PROTECTED_AREAS)
    governance_payload = {
        "title": title,
        "problem": rationale,
        "proposed_change": change,
        "evidence": payload.get("evidence"),
        "affected_areas": affected,
        "risk_level": payload.get("risk_level", "medium"),
        "author": "agent:self-improvement",
        "reversible": payload.get("reversible", False),
        "tests_required": payload.get("tests_required"),
        "rollback_plan": payload.get("rollback_plan"),
    }
    try:
        governed = evolution_governance.build_proposal(governance_payload)
    except evolution_governance.EvolutionProposalError as exc:
        raise EvolutionRequestError(str(exc)) from exc
    proposal = {
        "id": uuid.uuid4().hex,
        "title": title,
        "domain": domain,
        "rationale": rationale,
        "proposed_change": change,
        "protected_areas": sorted(set(protected)),
        "status": "blocked_for_security_review" if blocked_areas else "awaiting_owner_review",
        "blocked_areas": blocked_areas,
        "created_at": governed.created_at,
        "governance": evolution_governance.proposal_dict(governed),
        "governance_decision": None,
        "execution_authorized": False,
        "deployment_authorized": False,
        "owner_approval_required": True,
        "test_plan_required": True,
        "tests_passed": False,
    }
    _proposals[proposal["id"]] = proposal
    _governance_proposals[proposal["id"]] = governed
    return proposal


def list_proposals():
    return {"proposals": list(reversed(list(_proposals.values()))), "count": len(_proposals)}


def review_proposal(proposal_id, decision, *, actor, tests_passed, rationale):
    """Record distinct human review; approval requires passing tests and never permits deploy."""
    proposal = _proposals.get(str(proposal_id))
    if proposal is None:
        return None
    if decision not in {"approve_for_isolated_build", "reject"}:
        raise EvolutionRequestError("Decision must be approve_for_isolated_build or reject")
    if proposal["blocked_areas"]:
        raise EvolutionRequestError("Protected-area changes cannot be approved through this workflow")
    governed = _governance_proposals.get(str(proposal_id))
    if governed is None:
        raise EvolutionRequestError("Governance record is missing; proposal cannot be approved")
    try:
        decision_record = evolution_governance.approval_decision(
            governed, actor, decision == "approve_for_isolated_build",
            tests_passed, rationale
        )
    except evolution_governance.EvolutionProposalError as exc:
        raise EvolutionRequestError(str(exc)) from exc
    proposal["status"] = (
        "approved_for_isolated_build" if decision == "approve_for_isolated_build" else "rejected"
    )
    proposal["governance_decision"] = decision_record
    proposal["tests_passed"] = tests_passed
    # This approval is only for an isolated build. Deployment is never authorized here.
    proposal["execution_authorized"] = decision == "approve_for_isolated_build"
    proposal["deployment_authorized"] = False
    return proposal


def canary_eligibility(proposal_id, *, tests_passed, monitoring_ready,
                       rollback_verified, owner_pre_authorized):
    """Report eligibility only; this function cannot release or deploy anything."""
    proposal = _proposals.get(str(proposal_id))
    governed = _governance_proposals.get(str(proposal_id))
    if proposal is None or governed is None:
        return None
    status = "approved" if proposal["status"] == "approved_for_isolated_build" else "proposed"
    governed = replace(governed, status=status)
    result = evolution_governance.canary_eligibility(
        governed, tests_passed=tests_passed, monitoring_ready=monitoring_ready,
        rollback_verified=rollback_verified, owner_pre_authorized=owner_pre_authorized
    )
    return {**result, "release_executed": False, "deployment_authorized": False}


def reset_memory_for_tests():
    _signals.clear()
    _proposals.clear()
    _governance_proposals.clear()
