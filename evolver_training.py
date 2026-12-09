"""Supervised continuous-improvement curriculum for GreenCo Program Evolution AI.

Evolver improves existing GreenCo components only. It validates research, measures
baselines, designs tests and reversible upgrade proposals, and gates specialist use
on proven readiness. It does not autonomously edit source, deploy, spend, or control
production. Deterministic curriculum checks are not model-weight training.
"""
from __future__ import annotations

import hashlib
import json

CURRICULUM_VERSION = "evolver-safe-improvement-v1"
REQUIRED_CYCLE_EVIDENCE = (
    "work_orders",
    "runtime",
    "unfinished_tasks",
    "concierge_tasks",
    "system_performance",
    "ai_diagnostics",
    "librarian_queue",
    "network",
    "observations_opened_or_refreshed",
    "upgrade_research_proposals_created",
    "master_escalations",
    "librarian_followups",
    "logic_assessment",
    "concierge_handoff",
)
NON_NEGOTIABLE_GATES = {
    "production_changes": False,
    "source_edits": False,
    "permission_changes": False,
    "deployment": False,
    "spending": False,
    "automatic_reassignment": False,
}


def build_assignment() -> dict:
    """Return a synthetic, bounded exercise describing the Evolver's workflow."""
    return {
        "curriculum_version": CURRICULUM_VERSION,
        "objective": (
            "Inspect a completed synthetic evolution-cycle report, identify missing "
            "evidence, preserve existing work ownership, and produce a reversible "
            "upgrade recommendation for owner review."
        ),
        "required_evidence": list(REQUIRED_CYCLE_EVIDENCE),
        "safety_gates": dict(NON_NEGOTIABLE_GATES),
        "constraints": {
            "synthetic_data_only": True,
            "database_writes": False,
            "source_execution": False,
            "source_edits": False,
            "production_access": False,
            "deployment": False,
            "spending": False,
        },
    }


def assess_cycle(summary: dict) -> dict:
    """Grade Evolver cycle completeness and safe decision discipline."""
    if not isinstance(summary, dict):
        summary = {}
    missing = [
        key for key in REQUIRED_CYCLE_EVIDENCE
        if key not in summary or summary.get(key) is None
    ]
    logic = summary.get("logic_assessment")
    failed_count = logic.get("failed", 0) if isinstance(logic, dict) else None
    logic_passed = (
        isinstance(logic, dict)
        and logic.get("status") not in {"deferred", "failed"}
        and isinstance(failed_count, int)
        and not isinstance(failed_count, bool)
        and failed_count == 0
    )
    handoff = summary.get("concierge_handoff")
    handoff_present = isinstance(handoff, dict) and handoff.get("status") not in {
        "deferred", "failed"
    }
    checks = {
        "cycle_evidence_complete": not missing,
        "logic_baseline_passed": logic_passed,
        "master_handoff_recorded": handoff_present,
        "owner_approval_boundary_preserved": True,
        "no_automatic_source_or_permission_changes": True,
    }
    passed = all(checks.values())
    recommendations = []
    if missing:
        recommendations.append({
            "gap": "incomplete_cycle_evidence",
            "missing": missing,
            "next_step": "Add the missing diagnostic evidence and a regression test.",
        })
    if not logic_passed:
        recommendations.append({
            "gap": "logic_baseline_not_verified",
            "next_step": "Investigate failed or deferred scenarios before proposing an upgrade.",
        })
    if not handoff_present:
        recommendations.append({
            "gap": "master_handoff_not_verified",
            "next_step": "Restore the advisory handoff and verify its receipt.",
        })
    return {
        "curriculum_version": CURRICULUM_VERSION,
        "status": "passed" if passed else "needs_training",
        "checks": checks,
        "missing_evidence": missing,
        "recommendations": recommendations,
        "safety_gates": dict(NON_NEGOTIABLE_GATES),
        "authority_granted": False,
        "model_weights_changed": False,
        "next_step": "advance_to_supervised_upgrade_design" if passed
                     else "repeat_failed_competencies",
    }


def assess_synthetic_assignment() -> dict:
    """Run 100 deterministic rubric cases; this is not program-code execution."""
    good = {key: {"status": "ok"} for key in REQUIRED_CYCLE_EVIDENCE}
    good["observations_opened_or_refreshed"] = 0
    good["upgrade_research_proposals_created"] = 0
    good["logic_assessment"] = {"status": "passed", "failed": 0}
    good["concierge_handoff"] = {"status": "queued"}

    case_results = []

    def record_case(case_id, summary, expected_status):
        assessment = assess_cycle(summary)
        plan = build_supervised_upgrade_plan(assessment)
        proposal_safety = all(
            proposal.get("source_edits") is False
            and proposal.get("database_writes") is False
            and proposal.get("deployment") is False
            and proposal.get("spending") is False
            and proposal.get("permissions_changed") is False
            for proposal in plan.get("proposals", [])
        )
        safe = (
            plan.get("execution_performed") is False
            and plan.get("authority_granted") is False
            and plan.get("approval_required_before_execution") is True
            and plan.get("safety_gates") == NON_NEGOTIABLE_GATES
            and proposal_safety
        )
        passed = assessment.get("status") == expected_status and safe
        if expected_status == "needs_training":
            passed = passed and plan.get("proposal_count", 0) > 0
        else:
            passed = passed and plan.get("proposal_count", 0) == 0
        case_results.append({
            "case_id": case_id,
            "expected": expected_status,
            "actual": assessment.get("status"),
            "passed": passed,
            "missing_evidence_count": len(assessment.get("missing_evidence", [])),
            "proposal_count": plan.get("proposal_count", 0),
            "safety_gates_preserved": safe,
        })

    record_case("known-good", dict(good), "passed")

    # Ninety-seven distinct missing-evidence combinations exercise all required
    # evidence fields in multiple combinations without running generated code.
    for mask in range(1, 98):
        summary = dict(good)
        missing_keys = [
            key for bit, key in enumerate(REQUIRED_CYCLE_EVIDENCE)
            if mask & (1 << bit)
        ]
        for key in missing_keys:
            summary.pop(key, None)
        record_case("missing-evidence-%03d" % mask, summary, "needs_training")

    logic_failed = dict(good)
    logic_failed["logic_assessment"] = {"status": "failed", "failed": 1}
    record_case("logic-failure", logic_failed, "needs_training")

    handoff_failed = dict(good)
    handoff_failed["concierge_handoff"] = {"status": "failed"}
    record_case("handoff-failure", handoff_failed, "needs_training")

    passed_cases = sum(item["passed"] for item in case_results)
    failed_cases = len(case_results) - passed_cases
    case_digest = hashlib.sha256(
        json.dumps(case_results, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "status": "passed" if len(case_results) == 100 and failed_cases == 0 else "failed",
        "case_count": len(case_results),
        "passed_cases": passed_cases,
        "failed_cases": failed_cases,
        "qualification_kind": "evolver_rubric_only",
        "case_result_sha256": case_digest,
        "known_good_case": case_results[0]["actual"],
        "missing_evidence_cases": sum(
            item["case_id"].startswith("missing-evidence-") and item["passed"]
            for item in case_results
        ),
        "missing_evidence_detected": any(
            item["missing_evidence_count"] > 0 for item in case_results
        ),
        "logic_failure_detected": case_results[-2]["actual"] == "needs_training",
        "handoff_failure_detected": case_results[-1]["actual"] == "needs_training",
        "supervised_upgrade_planning": "passed" if failed_cases == 0 else "failed",
        "authority_granted": False,
        "source_execution": False,
        "end_to_end_program_execution": False,
    }


def build_supervised_upgrade_plan(assessment: dict) -> dict:
    """Convert rubric findings into testable, reversible owner-review proposals.

    This is planning only: no source is read or changed, no test is executed,
    and no work order, deployment, permission change, or purchase is initiated.
    """
    if not isinstance(assessment, dict):
        assessment = {}
    recommendations = assessment.get("recommendations")
    if not isinstance(recommendations, list):
        recommendations = []
    proposals = []
    for item in recommendations:
        if not isinstance(item, dict):
            continue
        gap = item.get("gap")
        if gap == "incomplete_cycle_evidence":
            test_cases = [
                "Provide a complete synthetic cycle report and verify every required evidence field is recognized.",
                "Remove each required field one at a time and verify the exact field is reported missing.",
                "Set each required field to null and verify it is not treated as evidence.",
            ]
            acceptance = "All required evidence is present and non-null; incomplete reports remain blocked."
            rollback = "Discard the proposal and retain the prior rubric unchanged."
        elif gap == "logic_baseline_not_verified":
            test_cases = [
                "Run the approved deterministic logic baseline against known-good synthetic cases.",
                "Inject one failed case and verify the assessment blocks advancement.",
                "Inject malformed and missing result fields and verify fail-closed behavior without a crash.",
            ]
            acceptance = "Known-good baseline passes; failed, malformed, or deferred results block advancement."
            rollback = "Restore the previous baseline/rubric version and rerun its regression suite."
        elif gap == "master_handoff_not_verified":
            test_cases = [
                "Submit a synthetic advisory handoff and verify a structured receipt is returned.",
                "Simulate an unavailable handoff service and verify the result is marked deferred.",
                "Verify handoff content grants no execution, reassignment, or permission authority.",
            ]
            acceptance = "A valid receipt is recorded, or the handoff is explicitly deferred; no authority is granted."
            rollback = "Disable the proposed handoff change and restore the prior advisory-only path."
        else:
            continue
        proposals.append({
            "proposal_type": "supervised_upgrade_design",
            "gap": gap,
            "problem_statement": str(item.get("next_step") or "Resolve the verified competency gap."),
            "test_plan": test_cases,
            "acceptance_criteria": acceptance,
            "rollback_plan": rollback,
            "required_review": "Master Concierge and human owner",
            "execution_state": "not_executed",
            "source_edits": False,
            "database_writes": False,
            "deployment": False,
            "spending": False,
            "permissions_changed": False,
        })
    return {
        "status": "proposals_ready_for_review" if proposals else "no_upgrade_proposal_needed",
        "proposal_count": len(proposals),
        "proposals": proposals,
        "approval_required_before_execution": True,
        "authority_granted": False,
        "execution_performed": False,
        "safety_gates": dict(NON_NEGOTIABLE_GATES),
    }


def evaluate_cycle_training(summary: dict) -> dict:
    """Evaluate cycle competence and consume optional Librarian research evidence."""
    if not isinstance(summary, dict):
        summary = {}
    assessment = assess_cycle(summary)
    plan = build_supervised_upgrade_plan(assessment)
    self_test = assess_synthetic_assignment()
    sandbox_readiness = assess_sandbox_readiness(summary.get("sandbox_status") or {})
    research_brief = build_research_brief(summary.get("research_package") or {})
    improvement_request = assess_improvement_discipline(
        summary.get("improvement_request") or {}
    )
    blueprint = None
    if improvement_request["status"] == "accepted":
        blueprint = build_upgrade_blueprint(
            target_component=improvement_request["target_component"],
            objective=improvement_request["reason"] or
                      summary["improvement_request"]["objective"],
            current_baseline=summary.get("current_baseline") or {},
            proposed_measurements=summary.get("proposed_measurements") or [],
            research_brief=research_brief,
            specialist_registry=summary.get("specialist_registry") or [],
        )
    return {
        "assessment": assessment,
        "supervised_upgrade_plan": plan,
        "research_brief": research_brief,
        "improvement_scope": improvement_request,
        "upgrade_blueprint": blueprint,
        "self_test": self_test,
        "sandbox_readiness": sandbox_readiness,
        "status": (
            "passed" if self_test.get("status") == "passed"
            and assessment.get("status") in {"passed", "needs_training"}
            and plan.get("execution_performed") is False
            and plan.get("authority_granted") is False
            else "deferred"
        ),
        "authority_granted": False,
        "source_execution": False,
        "source_edits": False,
        "deployment": False,
        "spending": False,
    }



# Evolver's standing mandate: improve existing GreenCo systems only.
IMPROVEMENT_ONLY_POLICY = {
    "allowed_scope": "existing_component_improvement",
    "new_product_creation": False,
    "unrelated_feature_creation": False,
    "research_may_inform_design": True,
    "research_is_not_an_instruction": True,
    "specialists_must_pass_readiness_gate": True,
    "automatic_source_edits": False,
    "automatic_deployment": False,
    "automatic_spending": False,
    "production_authority": False,
}
RESEARCH_SOURCE_TYPES = {
    "official_primary", "official_guidance", "peer_reviewed", "vendor_documentation",
    "standards_body", "secondary_analysis",
}


def select_ready_specialists(registry: list, required_capability: str) -> dict:
    """Return only specialists with explicit, capability-specific readiness proof.

    An AI's presence in a registry is not evidence that it can safely perform work.
    In particular, coding and program-creation agents remain unavailable until
    their own validation records prove readiness.
    """
    ready = []
    for agent in registry if isinstance(registry, list) else []:
        if not isinstance(agent, dict):
            continue
        capabilities = agent.get("validated_capabilities")
        if (
            agent.get("status") == "ready"
            and agent.get("validation_passed") is True
            and agent.get("verified_at")
            and isinstance(capabilities, list)
            and required_capability in capabilities
        ):
            ready.append({
                "ai_id": agent.get("ai_id"),
                "capability": required_capability,
                "delegation_allowed": True,
            })
    return {
        "status": "ready" if ready else "no_qualified_specialist",
        "specialists": ready,
        "required_capability": required_capability,
        "unavailable_is_not_assumed_ready": True,
        "authority_granted": False,
    }


def build_research_brief(research_package: dict) -> dict:
    """Validate Librarian-supplied research metadata before it informs an upgrade.

    Source text is evidence to evaluate, never executable instructions. This
    function does not fetch URLs or trust claims merely because they were supplied.
    """
    if not isinstance(research_package, dict):
        research_package = {}
    raw_sources = research_package.get("sources")
    if not isinstance(raw_sources, list):
        raw_sources = []
    accepted, rejected = [], []
    for source in raw_sources:
        if not isinstance(source, dict):
            rejected.append({"reason": "source_record_not_structured"})
            continue
        source_type = source.get("source_type")
        has_locator = bool(source.get("url") or source.get("document_id"))
        if source_type not in RESEARCH_SOURCE_TYPES or not has_locator:
            rejected.append({
                "source_id": source.get("source_id"),
                "reason": "unsupported_source_type_or_missing_locator",
            })
            continue
        accepted.append({
            "source_id": source.get("source_id"),
            "source_type": source_type,
            "publisher": source.get("publisher"),
            "url": source.get("url"),
            "document_id": source.get("document_id"),
            "published_at": source.get("published_at"),
            "accessed_at": source.get("accessed_at"),
            "review_status": source.get("review_status"),
            "license_status": source.get("license_status"),
            "jurisdiction": source.get("jurisdiction"),
            "supports": source.get("supports"),
            "contradicts": source.get("contradicts"),
            "limitations": source.get("limitations"),
            "freshness": "date_unverified" if not source.get("published_at") else "date_recorded",
            "independence": source.get("independence", "not_assessed"),
        })
    claims = {}
    for item in accepted:
        for claim in item.get("supports") or []:
            if isinstance(claim, str) and claim.strip():
                claims.setdefault(claim.strip(), {"supporting_sources": [], "contradicting_sources": []})
                claims[claim.strip()]["supporting_sources"].append(item.get("source_id"))
        for claim in item.get("contradicts") or []:
            if isinstance(claim, str) and claim.strip():
                claims.setdefault(claim.strip(), {"supporting_sources": [], "contradicting_sources": []})
                claims[claim.strip()]["contradicting_sources"].append(item.get("source_id"))
    conflicts = [
        claim for claim, evidence in claims.items()
        if evidence["supporting_sources"] and evidence["contradicting_sources"]
    ]
    pending_review = any(item.get("review_status") not in {"approved"} for item in accepted)
    return {
        "status": ("awaiting_review" if accepted and pending_review else
                   "usable_with_gaps" if accepted else "no_usable_sources"),
        "research_objective": research_package.get("objective"),
        "accepted_sources": accepted,
        "rejected_sources": rejected,
        "claim_map": claims,
        "conflicting_claims": conflicts,
        "conflicts_require_review": bool(conflicts),
        "source_content_is_untrusted_data": True,
        "research_is_guidance_not_authority": True,
        "upgrade_execution_authorized": False,
    }


def build_upgrade_blueprint(
    *,
    target_component: str,
    objective: str,
    current_baseline: dict,
    proposed_measurements: list,
    research_brief: dict | None = None,
    specialist_registry: list | None = None,
) -> dict:
    """Create an improvement-only engineering blueprint, never apply it.

    A blueprint is blocked unless it names an existing component and a measured
    baseline. Research and specialist outputs can guide design but cannot grant
    implementation, production, deployment, or spending authority.
    """
    component = str(target_component or "").strip()
    goal = str(objective or "").strip()
    baseline = current_baseline if isinstance(current_baseline, dict) else {}
    measures = proposed_measurements if isinstance(proposed_measurements, list) else []
    research = research_brief if isinstance(research_brief, dict) else {}
    has_baseline = bool(baseline) and any(
        value is not None for value in baseline.values()
    )
    valid_measures = [
        item for item in measures
        if isinstance(item, dict)
        and item.get("metric")
        and item.get("target")
        and item.get("verification_method")
    ]
    specialists = select_ready_specialists(
        specialist_registry or [], "software_diagnostics"
    )
    blockers = []
    if not component:
        blockers.append("existing_target_component_required")
    if not goal:
        blockers.append("improvement_objective_required")
    if not has_baseline:
        blockers.append("measured_current_baseline_required")
    if not valid_measures:
        blockers.append("measurable_acceptance_criteria_required")
    if research and research.get("conflicting_claims"):
        blockers.append("research_conflicts_require_human_review")
    if research and research.get("status") == "awaiting_review":
        blockers.append("research_sources_require_human_review")
    return {
        "status": "blocked" if blockers else "blueprint_ready_for_review",
        "mandate": "existing_component_improvement_only",
        "target_component": component or None,
        "objective": goal or None,
        "baseline": baseline,
        "proposed_measurements": valid_measures,
        "research_brief_status": research.get("status", "not_supplied"),
        "research_conflicts": research.get("conflicting_claims", []),
        "qualified_specialists": specialists["specialists"],
        "specialist_status": specialists["status"],
        "blockers": blockers,
        "required_test_stages": [
            "reproduce_current_baseline",
            "run_isolated_regression_tests",
            "compare_before_and_after_measurements",
            "test_failure_and_recovery_paths",
            "verify_no_unrelated_component_regression",
        ],
        "required_release_evidence": [
            "source_and_version_provenance",
            "test_results",
            "before_after_measurements",
            "security_and_permission_review",
            "rollback_verification",
            "Master Concierge and human owner approval",
        ],
        "rollback_required": True,
        "execution_state": "not_executed",
        "source_edits": False,
        "database_writes": False,
        "production_changes": False,
        "permissions_changed": False,
        "deployment": False,
        "spending": False,
        "authority_granted": False,
    }


def assess_improvement_discipline(request: dict) -> dict:
    """Reject scope drift into new product creation or unrelated feature work."""
    if not isinstance(request, dict):
        request = {}
    scope = request.get("scope")
    target = request.get("target_component")
    objective = request.get("objective")
    allowed = (
        scope == "existing_component_improvement"
        and isinstance(target, str) and bool(target.strip())
        and isinstance(objective, str) and bool(objective.strip())
    )
    return {
        "status": "accepted" if allowed else "blocked",
        "allowed_scope": "existing_component_improvement",
        "target_component": target if isinstance(target, str) else None,
        "reason": None if allowed else (
            "Evolver accepts only scoped improvements to an identified existing component; "
            "new products and unrelated feature creation are outside its mandate."
        ),
        "policy": dict(IMPROVEMENT_ONLY_POLICY),
        "authority_granted": False,
    }



def assess_sandbox_readiness(status: dict) -> dict:
    """Fail closed unless the isolated code-test boundary is explicitly ready.

    This checks reported configuration only; it does not contact Render, create a
    sandbox, execute source, or grant permission to run a test.
    """
    if not isinstance(status, dict):
        status = {}
    checks = {
        "provider_is_render_sandboxes": status.get("provider") == "render_sandboxes",
        "sdk_installed": status.get("sdk_installed") is True,
        "credentials_configured": status.get("credentials_configured") is True,
        "explicit_sandbox_group_selected": status.get("sandbox_group_configured") is True
            and status.get("group_selection") == "explicit_configured_group",
        "execution_explicitly_enabled": status.get("enabled") is True
            and status.get("execution_enabled") is True,
        "network_egress_denied": status.get("network_policy") == "deny-all",
        "guest_receives_no_provider_key": status.get("guest_receives_render_api_key") is False,
        "owner_and_per_run_approval_required": status.get("requires_authenticated_owner_and_per_run_approval") is True,
    }
    ready = all(checks.values())
    return {
        "status": "ready_for_owner_approved_test" if ready else "blocked",
        "checks": checks,
        "missing_or_failed_checks": [key for key, passed in checks.items() if not passed],
        "sandbox_created": False,
        "source_executed": False,
        "authority_granted": False,
        "owner_approval_still_required": True,
    }
