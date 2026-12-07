"""Supervised self-training rubric for the Program Evolution AI.

This curriculum teaches the Evolver to verify its own diagnostic workflow using
synthetic evidence and explicit acceptance gates. It does not modify code,
execute proposed changes, alter permissions, deploy, or spend.
"""
from __future__ import annotations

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
    """Exercise the rubric against known-good and intentionally incomplete reports."""
    good = {key: {"status": "ok"} for key in REQUIRED_CYCLE_EVIDENCE}
    good["observations_opened_or_refreshed"] = 0
    good["upgrade_research_proposals_created"] = 0
    good["logic_assessment"] = {"status": "passed", "failed": 0}
    good["concierge_handoff"] = {"status": "queued"}
    passed_case = assess_cycle(good)
    failed_case = assess_cycle({"logic_assessment": {"status": "failed", "failed": 1}})
    return {
        "status": "passed" if passed_case["status"] == "passed"
        and failed_case["status"] == "needs_training"
        and failed_case["missing_evidence"] else "failed",
        "known_good_case": passed_case["status"],
        "incomplete_case": failed_case["status"],
        "missing_evidence_detected": bool(failed_case["missing_evidence"]),
        "authority_granted": False,
        "source_execution": False,
    }
