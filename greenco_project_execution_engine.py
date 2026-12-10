"""Deterministic, review-only project execution blueprint builder.

Turns broad user goals into a traceable work breakdown. It does not dispatch agents,
write project records, access providers, spend money, execute code, or deploy systems.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any

VERSION = "greenco-project-execution-engine/0.1.0"
MAX_BRIEF_LENGTH = 8000
MAX_TASKS = 80


class ProjectBlueprintError(ValueError):
    """Raised for invalid project briefs or malformed task graphs."""


DOMAIN_RULES = {
    "software": ("software", "app", "application", "program", "api", "database", "game", "code"),
    "web": ("website", "web site", "web page", "gui", "interface", "portal", "dashboard"),
    "manufacturing": ("factory", "manufactur", "production line", "assembly", "plant", "robotics", "recycling"),
    "engineering": ("engineering", "structural", "electrical", "mechanical", "civil", "chemical", "materials", "robotics", "industrial"),
    "research": ("research", "experiment", "scientific", "study", "hypothesis", "laboratory", "physics", "astronomy", "astrophysics", "space science", "cosmology", "chemistry", "biology", "ecology", "geology", "climatology", "oceanography", "neuroscience", "mathematics", "statistics", "theoretical", "simulation", "scientific computing"),
    "genetics": ("genetic", "genetics", "genomics", "genome", "bioinformatics", "dna", "rna", "chromosome", "gene expression", "variant analysis"),
    "commerce": ("marketplace", "storefront", "sell", "sales", "vendor", "supply chain", "inventory"),
}

BASE_PHASES = (
    ("discovery", "Define the outcome, users, scope, constraints, jurisdiction, and success measures."),
    ("feasibility", "Assess technical, operational, safety, legal, environmental, and financial feasibility."),
    ("design", "Create architecture, requirements, interfaces, drawings or prototypes, and acceptance criteria."),
    ("resourcing", "Identify people, specialist roles, materials, suppliers, tools, schedule, and budget ranges."),
    ("implementation", "Build or configure the approved components in an isolated, reversible workspace."),
    ("verification", "Run functional, security, quality, safety, and acceptance checks with recorded evidence."),
    ("handoff", "Deliver documentation, ownership, training, operating procedures, and unresolved risks."),
    ("release", "Prepare a release plan; production, publication, purchase, or external action requires separate approval."),
)

SPECIALIST_MAP = {
    "software": ["software_architect", "programmer", "qa_engineer", "security_reviewer"],
    "web": ["web_designer", "gui_programmer", "accessibility_reviewer", "qa_engineer"],
    "manufacturing": ["industrial_engineer", "manufacturing_engineer", "robotics_engineer", "supply_chain_specialist"],
    "engineering": ["discipline_engineer", "systems_engineer", "safety_reviewer"],
    "research": ["research_analyst", "domain_scientist", "theoretical_scientist", "computational_scientist", "statistician", "research_methodologist", "methods_reviewer"],
    "genetics": ["geneticist", "molecular_biologist", "genomic_data_scientist", "bioinformatician", "genetic_counselor", "biosafety_ethics_reviewer"],
    "commerce": ["business_analyst", "procurement_specialist", "finance_reviewer"],
}

HIGH_IMPACT_TERMS = (
    "medical", "patient", "clinical", "human genetic", "human-subject", "gene therapy", "gene editing", "crispr", "bridge", "building", "structural", "electrical",
    "pressure vessel", "chemical", "hazardous", "aircraft", "vehicle",
    "environmental discharge", "life safety", "nuclear",
)

EXTERNAL_ACTION_TERMS = (
    "purchase", "pay", "transfer", "publish", "send email", "launch",
    "deploy", "production", "hire", "sign contract", "place order",
)


def _domains(brief: str) -> list[str]:
    folded = brief.casefold()
    found = [name for name, terms in DOMAIN_RULES.items()
             if any(term in folded for term in terms)]
    return found or ["general"]


def _task(task_id: str, phase: str, title: str, owner: str,
          depends_on: tuple[str, ...] = (), approval: str | None = None,
          acceptance: tuple[str, ...] = ()) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "phase": phase,
        "title": title,
        "accountable_role": owner,
        "depends_on": list(depends_on),
        "approval_gate": approval,
        "acceptance_checks": list(acceptance),
        "status": "proposed",
        "execution_enabled": False,
    }


def validate_task_graph(tasks: list[dict[str, Any]]) -> None:
    """Reject duplicate IDs, missing dependencies, and dependency cycles."""
    if not isinstance(tasks, list) or len(tasks) > MAX_TASKS:
        raise ProjectBlueprintError("Task graph must be a list of at most 80 tasks.")
    by_id = {}
    for item in tasks:
        if not isinstance(item, dict) or not isinstance(item.get("task_id"), str):
            raise ProjectBlueprintError("Every task requires a text task_id.")
        task_id = item["task_id"]
        if not task_id or task_id in by_id:
            raise ProjectBlueprintError("Task IDs must be non-empty and unique.")
        by_id[task_id] = item
    for item in tasks:
        dependencies = item.get("depends_on", [])
        if not isinstance(dependencies, list) or any(dep not in by_id for dep in dependencies):
            raise ProjectBlueprintError("Every dependency must reference an existing task.")
        if item["task_id"] in dependencies:
            raise ProjectBlueprintError("A task cannot depend on itself.")

    visiting, visited = set(), set()

    def visit(task_id: str) -> None:
        if task_id in visiting:
            raise ProjectBlueprintError("Task dependencies contain a cycle.")
        if task_id in visited:
            return
        visiting.add(task_id)
        for dependency in by_id[task_id].get("depends_on", []):
            visit(dependency)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in by_id:
        visit(task_id)


def build_project_blueprint(payload: dict[str, Any]) -> dict[str, Any]:
    """Build a structured, non-executable work breakdown from a user brief."""
    if not isinstance(payload, dict):
        raise ProjectBlueprintError("Project request must be an object.")
    brief = payload.get("objective")
    if not isinstance(brief, str) or not brief.strip():
        raise ProjectBlueprintError("Provide a project objective.")
    brief = brief.strip()
    if len(brief) > MAX_BRIEF_LENGTH:
        raise ProjectBlueprintError("Project objective exceeds 8,000 characters.")
    if any(ord(ch) < 32 and ch not in (chr(9), chr(10), chr(13)) for ch in brief):
        raise ProjectBlueprintError("Project objective contains control characters.")

    title = payload.get("title") or brief.splitlines()[0][:160]
    if not isinstance(title, str) or not title.strip():
        raise ProjectBlueprintError("Project title must be text.")
    title = title.strip()[:160]
    domains = _domains(brief)
    specialists = list(dict.fromkeys(
        role for domain in domains for role in SPECIALIST_MAP.get(domain, ["project_lead"])
    ))
    tasks = []
    previous = ()
    for index, (phase, description) in enumerate(BASE_PHASES, start=1):
        task_id = f"P{index:02d}"
        approval = None
        if phase == "resourcing":
            approval = "Owner approval required before committing funds, engaging vendors, or accepting obligations."
        elif phase == "implementation":
            approval = "Scope and isolated workspace approval required before execution."
        elif phase == "release":
            approval = "Separate explicit owner approval required before deployment, publication, or external action."
        tasks.append(_task(
            task_id, phase, description, "project_lead", previous, approval,
            ("Deliverable exists and is versioned.", "Evidence and unresolved issues are recorded.")
        ))
        previous = (task_id,)

    tasks.insert(1, _task(
        "P01A", "discovery", "Classify data, privacy, security, jurisdiction, and stakeholder requirements.",
        "privacy_and_security_reviewer", ("P01",), None,
        ("Data classes and access boundaries are documented.", "Sensitive-data handling is approved.")
    ))
    tasks[2]["depends_on"] = ["P01", "P01A"]

    if any(term in brief.casefold() for term in HIGH_IMPACT_TERMS):
        tasks.insert(2, _task(
            "SPECIAL-HUMAN-REVIEW", "feasibility",
            "Perform independent qualified review for safety-critical or regulated aspects.",
            "qualified_professional_reviewer", ("P01A",),
            "Mandatory qualified human review before implementation.",
            ("Review scope, credentials, findings, and sign-off are recorded.")
        ))
        # The design/feasibility phase cannot proceed past this review gate.
        tasks[3]["depends_on"] = ["P01", "P01A", "SPECIAL-HUMAN-REVIEW"]
    if "manufacturing" in domains or "engineering" in domains:
        safety_task = _task(
            "SPECIAL-SAFETY", "verification",
            "Obtain qualified discipline review, current standards, site-specific evidence, and required permits.",
            "qualified_engineer_and_safety_reviewer", ("P04",),
            "Mandatory human approval before construction, energizing, manufacture, or use.",
            ("Applicable standards and permits are identified.", "Qualified review is recorded.")
        )
        implementation_index = next(i for i, item in enumerate(tasks) if item["task_id"] == "P05")
        tasks.insert(implementation_index, safety_task)
        # Physical implementation is blocked until the qualified safety review passes.
        next(item for item in tasks if item["task_id"] == "P05")["depends_on"] = ["P04", "SPECIAL-SAFETY"]
    if any(term in brief.casefold() for term in EXTERNAL_ACTION_TERMS):
        tasks[0]["acceptance_checks"].append("External actions remain disabled until separately approved.")

    validate_task_graph(tasks)
    approvals = [
        "Approve requirements and project scope.",
        "Approve any real spend, vendor engagement, contracts, or financial commitment.",
        "Approve external account/data access and connector permissions.",
        "Approve execution in an isolated environment.",
        "Approve publication, deployment, production use, and other external side effects.",
    ]
    return {
        "kind": "greenco_project_blueprint",
        "engine_version": VERSION,
        "project": {"title": title, "objective": brief, "domains": domains},
        "status": "draft_for_review",
        "phases": [{"phase_id": key, "description": value} for key, value in BASE_PHASES],
        "tasks": tasks,
        "specialist_roles": specialists,
        "required_approvals": approvals,
        "risk_flags": {
            "qualified_review_required": bool(
                any(term in brief.casefold() for term in HIGH_IMPACT_TERMS)
                or "manufacturing" in domains or "engineering" in domains
            ),
            "external_action_detected": any(term in brief.casefold() for term in EXTERNAL_ACTION_TERMS),
            "budget_committed": False,
            "external_connections_used": False,
            "production_changes_performed": False,
        },
        "acceptance_policy": {
            "completion_requires": [
                "implemented_deliverable", "tests_passed", "independent_verification",
                "documentation", "owner_acceptance", "rollback_or_recovery_plan",
            ],
            "a_plan_is_not_execution": True,
        },
        "execution_enabled": False,
        "dispatch_enabled": False,
        "spending_enabled": False,
        "deployment_enabled": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def self_report() -> dict[str, Any]:
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-project-execution-engine",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="implemented_unverified",
        current_location="greenco_project_execution_engine.py",
        current_activity="Builds review-only project work breakdowns; does not dispatch or execute tasks.",
        evolution_notes="Deterministic project decomposition with dependency validation and explicit approval gates.",
        evidence="Module self-report on import; automated tests required for verification.",
        registration={
            "ai_id": "greenco-project-execution-engine",
            "name": "GreenCo Project Execution Engine",
            "role": "Project decomposition, work breakdown, specialist routing proposals, and acceptance planning",
            "domain": "general",
            "version": VERSION,
            "module_ref": "greenco_project_execution_engine.py",
            "capabilities": ["project_decomposition", "dependency_graph_validation", "approval_gate_planning"],
        },
    )


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo project execution engine registration failed: %s" % type(_registration_error).__name__)
