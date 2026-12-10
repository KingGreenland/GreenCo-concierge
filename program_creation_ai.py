"""Safe planning layer for GreenCo's Program Creation AI.

This module deliberately does not execute generated code, access customer systems,
call model providers, deploy artifacts, or perform financial actions. It converts a
user brief into a reviewable project specification until isolated execution,
provider credentials, tenant controls, and approval gates are implemented.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import re
from typing import Any

from ai_workforce import ADJACENT_BUILD_RULE

MAX_BRIEF_LENGTH = 12_000
MAX_TITLE_LENGTH = 160

# Conservative indicators for explicitly malicious software requests. This is a
# first-pass screening layer, not a complete safety classifier.
DISALLOWED_PATTERNS = (
    r"\b(ransomware|wiper malware|computer virus|worm malware)\b",
    r"\b(steal|exfiltrate)\s+(passwords|credentials|session cookies|private keys)\b",
    r"\b(keylogger|credential stealer|botnet)\b",
    r"\b(bypass authentication|evade antivirus|disable endpoint protection)\b",
    r"\b(unauthorized access|break into|hack into)\s+(someone else's|a third.party|remote|company|government)?\s*(computer|network|account|system|server)?\b",
)
DISALLOWED_RE = tuple(re.compile(p, re.IGNORECASE) for p in DISALLOWED_PATTERNS)

CATEGORIES = {
    "accounting": ("accounting", "invoice", "bookkeeping", "ledger", "billing"),
    "workflow": ("workflow", "schedule", "scheduling", "task", "project management"),
    "inventory": ("inventory", "stock control", "warehouse", "sku", "reorder"),
    "integration": ("integrate", "connect", "api", "sync", "interoperability"),
    "repair": ("repair", "debug", "bug", "modernize", "upgrade", "refactor"),
    "research": ("research", "simulation", "scientific", "analysis", "data"),
    "custom": (),
}


@dataclass(frozen=True)
class ProgramRequest:
    title: str
    description: str
    category: str
    target_platforms: tuple[str, ...] = ()
    languages: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()
    data_sensitivity: str = "unknown"
    requested_integrations: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProgramPlan:
    request: dict[str, Any]
    status: str
    safety_review: str
    phases: tuple[str, ...]
    required_approvals: tuple[str, ...]
    execution_enabled: bool
    deployment_enabled: bool
    adjacent_build_rule: dict[str, Any]
    commercial_terms: dict[str, Any]
    created_at: str
    knowledge_context: dict[str, Any] | None = None
    project_blueprint: dict[str, Any] | None = None


class ProgramRequestError(ValueError):
    """Raised when a program brief is invalid or outside supported scope."""


class ProgramSafetyBlock(ProgramRequestError):
    """Raised when a brief explicitly requests malicious software."""


def adjacent_build_rule_as_dict() -> dict[str, Any]:
    return {
        **ADJACENT_BUILD_RULE,
        "required_artifacts": list(ADJACENT_BUILD_RULE["required_artifacts"]),
        "prohibited_automatic_actions": list(ADJACENT_BUILD_RULE["prohibited_automatic_actions"]),
    }


def program_commercial_terms() -> dict[str, Any]:
    """Expose the approved pricing direction without activating collection."""
    return {
        "customer_upfront_creation_fee_minor": 0,
        "customer_upfront_creation_fee": "none",
        "participation_rate_bps": 500,
        "participation_scope": "eligible settled revenue attributable to a GreenCo-created or materially adapted program",
        "billing_trigger": "eligible settled transaction after an accepted agreement",
        "collection_enabled": False,
        "preview_ledger_adapter": "member_commercial.associate_program_income",
        "required_preview_inputs": [
            "settlement_status=settled",
            "settlement_evidence_ref",
            "accepted_agreement_ref",
        ],
        "ledger_behavior": "5 percent attribution preview only; no charge, collection, split, transfer or payout",
        "provider_usage_costs": "separate owner-approved per-request cost; never an automatic customer charge",
        "activation_requirements": [
            "accepted written customer agreement",
            "provider-supported transaction attribution and signed webhook verification",
            "refund, dispute, chargeback and reconciliation handling",
            "legal, tax and accounting review",
            "explicit owner approval to activate collection",
        ],
    }


def _clean_list(values: Any, field: str) -> tuple[str, ...]:
    if values is None:
        return ()
    if not isinstance(values, (list, tuple)):
        raise ProgramRequestError(f"{field} must be a list of text values.")
    cleaned = []
    for item in values:
        if not isinstance(item, str):
            raise ProgramRequestError(f"{field} must contain only text values.")
        value = item.strip()
        if value:
            if len(value) > 160:
                raise ProgramRequestError(f"Each {field} value must be 160 characters or fewer.")
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise ProgramRequestError(f"{field} contains unsupported control characters.")
            cleaned.append(value)
    return tuple(dict.fromkeys(cleaned))



def request_coordinator_capacity(domain: str, reason: str, capacity_report: dict, assigned_scopes=None) -> dict:
    """Submit a measured capacity request to the Coordination AI."""
    import concierge_coordination_ai
    try:
        return concierge_coordination_ai.receive_child_creation_request(
            "program_creation_ai", domain, reason, capacity_report, assigned_scopes
        )
    except concierge_coordination_ai.CoordinationError as exc:
        raise ProgramRequestError(str(exc)) from None


def classify_category(description: str) -> str:
    text = description.casefold()
    for category, terms in CATEGORIES.items():
        if any(term in text for term in terms):
            return category
    return "custom"


def screen_program_request(description: str) -> None:
    """Block clearly malicious intent; ambiguous security requests require review."""
    for pattern in DISALLOWED_RE:
        if pattern.search(description):
            raise ProgramSafetyBlock(
                "This request appears to seek malicious software or unauthorized access. "
                "GreenCo cannot create that program. Defensive, authorized security work "
                "must be scoped to systems the requester owns or is authorized to test."
            )


def build_program_request(payload: dict[str, Any]) -> ProgramRequest:
    if not isinstance(payload, dict):
        raise ProgramRequestError("A program request must be an object.")
    description = payload.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ProgramRequestError("Describe what the program should accomplish.")
    description = description.strip()
    if len(description) > MAX_BRIEF_LENGTH:
        raise ProgramRequestError(f"Description must be {MAX_BRIEF_LENGTH} characters or fewer.")
    if any((ord(ch) < 32 and ch not in "\\n\\r\\t") or ord(ch) == 127 for ch in description):
        raise ProgramRequestError("Description contains unsupported control characters.")
    screen_program_request(description)

    title = payload.get("title") or description.splitlines()[0][:MAX_TITLE_LENGTH]
    if not isinstance(title, str) or not title.strip():
        raise ProgramRequestError("Program title must be text.")
    title = title.strip()[:MAX_TITLE_LENGTH]

    if "category" not in payload or payload.get("category") in (None, ""):
        category = classify_category(description)
    else:
        category = payload.get("category")
    if not isinstance(category, str):
        raise ProgramRequestError("Category must be text.")
    if category not in CATEGORIES:
        category = "custom"

    sensitivity = payload.get("data_sensitivity", "unknown")
    if not isinstance(sensitivity, str) or sensitivity not in {"public", "internal", "confidential", "regulated", "unknown"}:
        raise ProgramRequestError("Unsupported data_sensitivity value.")

    return ProgramRequest(
        title=title,
        description=description,
        category=category,
        target_platforms=_clean_list(payload.get("target_platforms"), "target_platforms"),
        languages=_clean_list(payload.get("languages"), "languages"),
        constraints=_clean_list(payload.get("constraints"), "constraints"),
        data_sensitivity=sensitivity,
        requested_integrations=_clean_list(payload.get("requested_integrations"), "requested_integrations"),
    )


def create_program_plan(payload: dict[str, Any]) -> ProgramPlan:
    """Create a reviewable plan only; no model call, code execution, or deployment."""
    request = build_program_request(payload)
    phases = (
        "Clarify requirements, users, success measures, constraints, and acceptance tests.",
        "Inspect existing systems and choose an interoperable architecture and data contracts.",
        "Prepare a versioned implementation plan and identify dependencies and licensing obligations.",
        "Generate code only in an isolated, resource-limited development environment after approval.",
        "Run automated tests, dependency and secret scans, static analysis, and human code review.",
        "Test integrations with synthetic or explicitly authorized data and least-privilege credentials.",
        "Present the tested artifact, documentation, limitations, and rollback plan for user approval.",
        "Deploy only after separate production authorization and all applicable release gates pass.",
    )
    approvals = [
        "Customer approval of requirements and scope",
        "Approval before accessing external accounts, data, APIs, or repositories",
        "Human review before code execution against non-synthetic data",
        "Human approval before production deployment",
    ]
    if request.data_sensitivity in {"confidential", "regulated", "unknown"}:
        approvals.append("Privacy and data-classification review before real data is used")
    import greenco_agent_knowledge
    knowledge_context = greenco_agent_knowledge.draw_for_agent(
        "greenco-program-creation-ai",
        "Program architecture and implementation guidance: " + request.title + " " + request.description,
        limit=5,
    )
    from greenco_project_execution_engine import build_project_blueprint
    project_blueprint = build_project_blueprint({
        "title": request.title,
        "objective": request.description,
    })
    return ProgramPlan(
        request=asdict(request),
        status="draft_for_review",
        safety_review="initial_screen_only",
        phases=phases,
        required_approvals=tuple(approvals),
        execution_enabled=False,
        deployment_enabled=False,
        adjacent_build_rule=adjacent_build_rule_as_dict(),
        commercial_terms=program_commercial_terms(),
        created_at=datetime.now(timezone.utc).isoformat(),
        knowledge_context=knowledge_context,
        project_blueprint=project_blueprint,
    )


def generate_program_source(payload: dict[str, Any], *, opener=None) -> dict:
    """Generate one reviewable source artifact through the consent-gated model gateway.

    This function never writes files, executes generated code, or deploys. Provider
    processing and cost approval are required for each request; the owner-controlled
    MODEL_USAGE_ENABLED switch and protected credentials are also required.
    """
    if not isinstance(payload, dict):
        raise ProgramRequestError("A program-generation request is required.")
    request = build_program_request(payload)
    language = payload.get("language", "python")
    if not isinstance(language, str):
        raise ProgramRequestError("language must be text.")
    import model_gateway
    import fix_coding_ai
    import greenco_agent_knowledge

    shared_knowledge = greenco_agent_knowledge.draw_for_agent(
        "greenco-program-creation-ai",
        "Generate a safe program: " + request.title + ". " + request.description,
        limit=5,
    )
    reference_context = [
        {
            "title": str(item.get("title", "Reference"))[:180],
            "source_id": str(item.get("source_id", ""))[:180],
            "excerpt": str(item.get("excerpt", ""))[:1200],
            "license_status": item.get("license_status"),
            "review_status": item.get("review_status"),
        }
        for item in shared_knowledge.get("results", [])[:5]
        if isinstance(item, dict) and item.get("excerpt")
        and item.get("license_status") == "public_domain"
        and item.get("review_status") == "approved"
    ]

    generated = model_gateway.generate_source({
        "title": request.title,
        "description": request.description,
        "language": language,
        "constraints": list(request.constraints),
        "reference_context": reference_context,
        "data_sensitivity": request.data_sensitivity,
        "provider_processing_approved": payload.get("provider_processing_approved") is True,
        "model_usage_cost_approved": payload.get("model_usage_cost_approved") is True,
    }, opener=opener)

    extension = {
        "python": "py", "javascript": "js", "typescript": "ts",
        "html": "html", "css": "css",
    }.get(language)
    if extension is None:
        raise ProgramRequestError("The requested generation language is not supported.")
    review = fix_coding_ai.review_source({
        "title": request.title,
        "language": language,
        "source": generated["source"],
        "file_manifest": ["main." + extension],
        "project_context": request.description[:4000],
    })
    if review["repair_required"]:
        status = "generated_needs_repair"
    elif review["status"] == "partial_static_review":
        status = "generated_needs_full_validation"
    else:
        status = "generated_for_review"
    return {
        "kind": "greenco_program_source_artifact",
        "status": status,
        "request": asdict(request),
        "adjacent_build_rule": adjacent_build_rule_as_dict(),
        "commercial_terms": program_commercial_terms(),
        "artifact": {
            "filename": "main." + extension,
            "language": language,
            "source": generated["source"],
            "provider": generated["provider"],
            "model": generated["model"],
        },
        "coding_review": review,
        "shared_knowledge_context": shared_knowledge,
        "required_next_steps": [
            "Review the complete generated source and every static finding.",
            "Run supported parser/compiler and project-specific tests in an isolated workspace.",
            "Review dependencies, licenses, secrets, privacy and source provenance.",
            "Obtain explicit approval before any execution against non-synthetic data.",
        ],
        "source_written": False,
        "execution_enabled": False,
        "deployment_enabled": False,
        "human_review_required": True,
        "provider_processing_approved": payload.get("provider_processing_approved") is True,
        "model_usage_cost_approved": payload.get("model_usage_cost_approved") is True,
    }


def self_report():
    """Register Program Creation AI with its real planning/generation limits."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-program-creation-ai",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="program_creation_ai.py / loaded Concierge runtime",
        current_activity="Creates structured program plans and consent-gated source-generation requests; waiting for approved provider configuration and isolated validation.",
        evolution_notes="Generated source is review-only; no file writes, code execution, or deployment occur in this component.",
        evidence="Module self-report during application startup",
        registration={
            "ai_id": "greenco-program-creation-ai",
            "name": "GreenCo Program Creation AI",
            "role": "Requirements planning and supervised program source generation",
            "working_as": "Turns approved briefs into structured plans and, when external processing and cost are explicitly approved, generates a reviewable source artifact for Fix Coding AI validation.",
            "domain": "software",
            "version": "program-creation-ai/0.2.0",
            "module_ref": "program_creation_ai.py",
            "capabilities": ["requirements_analysis", "program_planning", "supervised_source_generation", "coding_ai_handoff"],
        },
    )


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-program-creation-ai: %s" % type(_registration_error).__name__)
