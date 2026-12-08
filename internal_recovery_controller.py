"""Internal GreenCo recovery controller.

This controller is independent of hosting-provider access. It inspects the
checked-out source tree and local tester registry, produces bounded plans, and
runs synthetic isolation drills. It does not query application data or mutate
production state. It may append redacted operational audit events to PostgreSQL.
"""
from __future__ import annotations

from pathlib import Path

import internal_test_system as test_system
from greenco_agent_tester import SERVICE_TESTER_PROFILES, create_agent_tester
from greenco_system_maintenance import registered_tester_status, OVERLAY_VERSION

VERSION = "greenco-internal-recovery/1.0.0"
_TRUSTED_ROOT = Path(__file__).resolve().parent
_FAILURE_CODES = {
    "source_syntax_failure",
    "agent_tester_degraded",
    "agent_tester_missing",
    "overlay_version_mismatch",
    "source_coverage_gap",
    "database_unavailable",
    "network_unavailable",
    "credential_unavailable",
}
_BLOCKED_ACTIONS = (
    "production_deployment",
    "production_database_restore",
    "secret_readback_or_rotation",
    "hosting_control_plane_changes",
    "network_policy_changes",
    "paid_infrastructure_activation",
    "arbitrary_shell_or_filesystem_access",
)


class InternalRecoveryError(ValueError):
    """A recovery request is outside the internal controller's safe contract."""


def _record_operational_event(requester, event_type, metadata=None, severity="info"):
    try:
        import greenco_operational_log as log
        controller_result = log.record_event(
            "greenco-internal-recovery", event_type,
            severity=severity, actor_id=requester, metadata=metadata or {},
        )
        requester_result = {"recorded": True}
        if requester and requester != "greenco-internal-recovery":
            requester_result = log.record_event(
                requester, "recovery." + event_type.split(".")[-1],
                severity=severity, metadata={"controller": VERSION, **(metadata or {})},
            )
        return bool(controller_result.get("recorded") and requester_result.get("recorded"))
    except Exception:
        # Operational logging must never expand the controller's recovery authority.
        return False


def _trusted_root(repository_root=None) -> Path:
    root = Path(repository_root or _TRUSTED_ROOT).resolve()
    if root != _TRUSTED_ROOT:
        raise InternalRecoveryError("Recovery inspection is restricted to the Concierge source root.")
    return root


def build_recovery_snapshot(repository_root=None, *, requester="greenco-concierge-evolution-test") -> dict:
    """Inspect local source and tester evidence without contacting external systems."""
    root = _trusted_root(repository_root)
    if not isinstance(requester, str) or not requester.strip() or len(requester) > 80:
        raise InternalRecoveryError("A bounded requester identity is required.")
    log_recorded = _record_operational_event(requester, "recovery.snapshot_requested")
    try:
        import greenco_operational_log
        operational_log_systems = greenco_operational_log.list_systems()
        operational_log_index_status = "available"
    except Exception as log_error:
        operational_log_systems = []
        operational_log_index_status = "unavailable"
        operational_log_error_code = type(log_error).__name__
    else:
        operational_log_error_code = None
    assessment = test_system.build_system_assessment(root)
    testers = registered_tester_status()
    by_id = {row["ai_id"]: row for row in testers}
    expected = set(SERVICE_TESTER_PROFILES)
    missing = sorted(expected - set(by_id))
    unexpected = sorted(set(by_id) - expected)
    stale = sorted(
        ai_id for ai_id in expected & set(by_id)
        if by_id[ai_id].get("overlay_version") != OVERLAY_VERSION
    )
    unhealthy = sorted(
        ai_id for ai_id in expected & set(by_id)
        if by_id[ai_id].get("state") != "ready"
    )
    registry_errors = assessment["inventory"].get("registry_errors", [])
    source_gaps = assessment.get("unclassified_source_modules", [])
    if missing:
        state = "not_initialized"
    elif registry_errors or stale or unhealthy or source_gaps:
        state = "degraded"
    else:
        state = "ready"
    return {
        "controller_version": VERSION,
        "requester": requester,
        "state": state,
        "source_assessment": {
            "status": assessment["overall_status"],
            "component_count": assessment["inventory"]["component_count"],
            "source_module_count": assessment["source_module_count"],
            "unclassified_source_modules": source_gaps,
            "registry_errors": registry_errors,
        },
        "agent_testers": {
            "expected_count": len(expected),
            "registered_count": len(testers),
            "missing": missing,
            "unexpected": unexpected,
            "overlay_mismatches": stale,
            "not_ready": unhealthy,
            "testers": testers,
        },
        "recovery_capabilities": [
            "inspect_local_source_inventory",
            "inspect_agent_tester_health",
            "plan_bounded_recovery",
            "run_synthetic_failure_isolation_drill",
            "export_non_secret_recovery_manifest",
        ],
        "unavailable_actions": list(_BLOCKED_ACTIONS),
        "operational_logs": {
            "index_status": operational_log_index_status,
            "stream_count": len(operational_log_systems),
            "streams": operational_log_systems,
            "error_code": operational_log_error_code,
            "write_recorded": log_recorded,
            "durability_source": "PostgreSQL",
        },
        "safety": {
            "network_accessed": False,
            "database_accessed": False,
            "operational_log_database_accessed": (
                log_recorded or operational_log_index_status == "available"
            ),
            "operational_log_write_attempted": True,
            "secrets_read": False,
            "production_state_changed": False,
            "deployment_performed": False,
            "paid_action_performed": False,
        },
        "runtime_recovery_verified": False,
        "live_matrix_access_verified": False,
    }


def plan_recovery(failure_code: str, repository_root=None, *, requester="greenco-concierge-evolution-test") -> dict:
    """Return a deterministic, non-mutating recovery plan for a known failure class."""
    _trusted_root(repository_root)
    if not isinstance(failure_code, str) or failure_code not in _FAILURE_CODES:
        raise InternalRecoveryError("Unsupported recovery failure category.")
    _record_operational_event(requester, "recovery.plan_requested", {"failure_code": failure_code})
    steps = {
        "source_syntax_failure": [
            "Identify the exact source file and syntax location from static-test evidence",
            "Prepare a minimal correction on an isolated development branch",
            "Run the full offline and regression suites before proposing the change",
        ],
        "agent_tester_degraded": [
            "Read the affected tester's sanitized check history",
            "Re-run only its isolated local checks after reviewing the failing check",
            "Compare the result with the independent tester pool and overlay version",
        ],
        "agent_tester_missing": [
            "Compare runtime module registration with SERVICE_TESTER_PROFILES",
            "Verify the module import and its explicit service identity mapping",
            "Create its isolated tester only after the module contract is confirmed",
        ],
        "overlay_version_mismatch": [
            "Inspect the affected tester's contract and overlay versions",
            "Apply the compatibility overlay independently when the tester is idle",
            "Verify overlay parity across the complete tester registry",
        ],
        "source_coverage_gap": [
            "Classify the unassigned source module by responsibility and risk",
            "Add a domain-specific static or synthetic test profile",
            "Re-run source inventory and full regression tests",
        ],
        "database_unavailable": [
            "Record only database configuration presence and sanitized error category",
            "Keep matrix writes and dependent jobs paused",
            "Resume only after a separately authorized connection test against an isolated database",
        ],
        "network_unavailable": [
            "Keep outbound research queues paused and preserve pending work identifiers",
            "Use local source and cached evidence for diagnosis",
            "Retry only through the approved connection-checker path after network policy is verified",
        ],
        "credential_unavailable": [
            "Do not guess, regenerate, or expose credentials",
            "Use the owner's approved credential recovery procedure outside application logs",
            "Verify access using a least-privilege test and record metadata only",
        ],
    }[failure_code]
    return {
        "controller_version": VERSION,
        "requester": requester,
        "failure_code": failure_code,
        "status": "plan_ready",
        "steps": steps,
        "automatic_mutation_performed": False,
        "owner_approval_required_for": list(_BLOCKED_ACTIONS),
    }


def run_synthetic_recovery_drill(repository_root=None, *, requester="greenco-concierge-evolution-test") -> dict:
    """Prove tester isolation with throwaway in-memory testers and no live resources."""
    _trusted_root(repository_root)
    log_recorded = _record_operational_event(requester, "recovery.synthetic_drill_requested")
    failing = create_agent_tester("greenco-recovery-drill-failing", "synthetic")
    healthy = create_agent_tester("greenco-recovery-drill-healthy", "synthetic")
    failing.register_check("injected_synthetic_failure", lambda context: False)
    failure_report = failing.run()
    healthy_report = healthy.run()
    failing_history = failing.history()
    healthy_history = healthy.history()
    histories_are_independent = (
        len(failing_history) == 1
        and len(healthy_history) == 1
        and failing_history[0] is not healthy_history[0]
        and failing_history[0]["ai_id"] == failing.ai_id
        and healthy_history[0]["ai_id"] == healthy.ai_id
    )
    passed = (
        failure_report["state"] == "degraded"
        and healthy_report["state"] == "ready"
        and failing.ai_id != healthy.ai_id
        and histories_are_independent
    )
    return {
        "controller_version": VERSION,
        "requester": requester,
        "drill": "independent_tester_failure_isolation",
        "status": "passed" if passed else "failed",
        "evidence": {
            "injected_tester_state": failure_report["state"],
            "independent_tester_state": healthy_report["state"],
            "histories_are_independent": histories_are_independent,
        },
        "safety": {
            "network_accessed": False,
            "database_accessed": False,
            "operational_log_database_accessed": log_recorded,
            "operational_log_write_attempted": True,
            "production_state_changed": False,
            "registered_agent_pool_changed": False,
            "secrets_read": False,
        },
    }


def recovery_manifest(repository_root=None) -> dict:
    """Return static recovery pointers; no host-specific or secret material."""
    _trusted_root(repository_root)
    return {
        "repository": "KingGreenland/GreenCo-concierge",
        "development_recovery_branch": "feature/independent-agent-testers-2026-12-07",
        "internal_test_foundation_branch": "feature/internal-testing-system-foundation",
        "recovery_controller": "internal_recovery_controller.py",
        "recovery_policy": "read-only diagnostics and reviewed development changes only",
        "operational_log_store": {
            "table": "greenco_operational_events",
            "append_only": True,
            "central_index": "greenco_operational_log.list_systems",
            "chain_verification": "greenco_operational_log.verify_chain",
            "backup_restore_verified": False,
        },
        "known_good_revision_policy": "Use the last CI-passing commit recorded in the repository; never infer a good revision from branch name.",
        "blocked": list(_BLOCKED_ACTIONS),
    }
