"""Governed self-improvement loop with durable PostgreSQL storage when configured.

Only minimized, non-sensitive outcome signals and reviewable proposals are stored.
No source is executed, no permission is changed, no money is spent, and no deployment
is authorized by this module.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import re
import uuid

import database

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


def _database_enabled():
    return bool(database.database_url())


def _ensure_database():
    if not _database_enabled():
        return False
    try:
        database.initialize()
    except Exception:
        raise EvolutionRequestError("Durable learning storage is configured but unavailable; no change was recorded.") from None
    return True


def _iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


def _proposal_from_row(row):
    if row is None:
        return None
    result = dict(row)
    result["id"] = result.pop("proposal_id")
    result["created_at"] = _iso(result.get("created_at"))
    result["reviewed_at"] = _iso(result.get("reviewed_at"))
    result["protected_areas"] = result.get("protected_areas") or []
    result["blocked_areas"] = result.get("blocked_areas") or []
    result["owner_approval_required"] = True
    result["test_plan_required"] = True
    return result


def record_outcome(payload):
    """Record a bounded learning signal; raw prompts, code and personal data are rejected."""
    if not isinstance(payload, dict):
        raise EvolutionRequestError("A learning event object is required")
    outcome = payload.get("outcome")
    domain = payload.get("domain", "general")
    if not isinstance(outcome, str) or outcome not in ALLOWED_OUTCOMES:
        raise EvolutionRequestError("Unsupported task outcome")
    if not isinstance(domain, str) or domain not in ALLOWED_DOMAINS:
        raise EvolutionRequestError("Unsupported capability domain")
    signal = {
        "id": uuid.uuid4().hex,
        "domain": domain,
        "outcome": outcome,
        "issue": _text(payload.get("issue"), "issue", 400),
        "lesson": _text(payload.get("lesson"), "lesson", 400),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if _ensure_database():
        try:
            stored = database.create_agent_learning_signal(signal)
        except Exception:
            raise EvolutionRequestError("Durable learning storage failed; the signal was not accepted.") from None
        signal["created_at"] = _iso(stored["created_at"])
        retention = "durable_postgresql"
        notice = "A minimized learning signal was saved to the connected GreenCo database."
    else:
        retention = "process_memory_only"
        notice = "Database storage is not configured; this signal will not survive a service restart."
    _signals.append(signal)
    del _signals[:-MAX_SIGNALS]
    return {"recorded": True, "signal_id": signal["id"], "retention": retention, "notice": notice}


def capability_report():
    persistence = False
    source = _signals
    storage_status = "process_memory_only"
    if _database_enabled():
        try:
            database.initialize()
            source = database.list_agent_learning_signals(2000)
            persistence = True
            storage_status = "durable_postgresql"
        except Exception:
            source = []
            storage_status = "configured_but_unavailable"
    counts = Counter((s["domain"], s["outcome"]) for s in source)
    domains = sorted({s["domain"] for s in source} | {"general"})
    report = []
    for domain in domains:
        completed = counts[(domain, "completed")]
        partial = counts[(domain, "partial")]
        blocked = counts[(domain, "blocked")]
        failed = counts[(domain, "failed")]
        total = completed + partial + blocked + failed
        gap_score = round((failed * 3 + blocked * 2 + partial) / (total * 3), 3) if total else 0.0
        report.append({"domain": domain, "observations": total, "completed": completed,
                       "partial": partial, "blocked": blocked, "failed": failed,
                       "gap_score": gap_score})
    count = sum(item["observations"] for item in report)
    return {
        "status": "learning_signals_available" if count else (
            "storage_unavailable" if storage_status == "configured_but_unavailable" else "awaiting_learning_signals"
        ),
        "signals_in_memory": len(_signals),
        "signals_persisted": count if persistence else 0,
        "persistence": persistence,
        "storage": storage_status,
        "model_training": False,
        "domains": report,
    }


def propose_improvement(payload):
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
    protected = sorted(set(protected))
    blocked_areas = sorted(set(protected) & PROTECTED_AREAS)
    proposal = {
        "id": uuid.uuid4().hex,
        "title": title,
        "domain": domain,
        "rationale": rationale,
        "proposed_change": change,
        "protected_areas": protected,
        "status": "blocked_for_security_review" if blocked_areas else "awaiting_owner_review",
        "blocked_areas": blocked_areas,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "execution_authorized": False,
        "deployment_authorized": False,
        "owner_approval_required": True,
        "test_plan_required": True,
    }
    if _ensure_database():
        try:
            stored = database.create_agent_evolution_proposal(proposal)
            return _proposal_from_row(stored)
        except Exception:
            raise EvolutionRequestError("Durable proposal storage failed; the proposal was not accepted.") from None
    _proposals[proposal["id"]] = proposal
    return proposal


def list_proposals():
    if _database_enabled():
        try:
            database.initialize()
            proposals = [_proposal_from_row(row) for row in database.list_agent_evolution_proposals()]
            return {"proposals": proposals, "count": len(proposals), "persistence": True}
        except Exception:
            raise EvolutionRequestError("Durable proposal storage is configured but unavailable.") from None
    proposals = list(reversed(list(_proposals.values())))
    return {"proposals": proposals, "count": len(proposals), "persistence": False}


def review_proposal(proposal_id, decision):
    if not isinstance(decision, str) or decision not in {"approve_for_isolated_build", "reject"}:
        raise EvolutionRequestError("Decision must be approve_for_isolated_build or reject")
    if _ensure_database():
        try:
            row = database.review_agent_evolution_proposal(proposal_id, decision)
            if row is None:
                existing = next(
                    (item for item in database.list_agent_evolution_proposals()
                     if str(item.get("proposal_id", item.get("id", ""))) == str(proposal_id)),
                    None,
                )
                if existing and existing.get("blocked_areas"):
                    raise EvolutionRequestError(
                        "Protected-area changes cannot be approved through this workflow"
                    )
                return None
        except EvolutionRequestError:
            raise
        except Exception:
            raise EvolutionRequestError("The durable proposal review could not be saved.") from None
        return _proposal_from_row(row)
    proposal = _proposals.get(str(proposal_id))
    if proposal is None:
        return None
    if proposal["blocked_areas"]:
        raise EvolutionRequestError("Protected-area changes cannot be approved through this workflow")
    if proposal["status"] != "awaiting_owner_review":
        raise EvolutionRequestError("Only proposals awaiting owner review can be decided")
    proposal["status"] = "rejected" if decision == "reject" else "approved_for_isolated_build"
    proposal["execution_authorized"] = decision == "approve_for_isolated_build"
    proposal["deployment_authorized"] = False
    return proposal


def reset_memory_for_tests():
    _signals.clear()
    _proposals.clear()
