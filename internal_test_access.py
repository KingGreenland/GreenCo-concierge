"""Fail-closed shared interface for agent access to the clone's offline test service.

Agent identity is attribution only, never authentication or permission elevation.
Only static, synthetic, and fake-adapter simulation tests are exposed here.
"""
from __future__ import annotations

from copy import deepcopy
import ast
from pathlib import Path
import re

import internal_test_system as test_system

VERSION = "greenco-agent-test-access/0.1.0"
_AGENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
_OFFLINE_PROFILES = frozenset({"static", "synthetic", "integration_simulation"})
_TRUSTED_REPOSITORY_ROOT = Path(__file__).resolve().parent

# One explicit source/test target per registered service-level AI. These targets
# are inventory metadata for the unified test system, not execution permissions.
AGENT_TEST_TARGETS = {
    "greenco-master-concierge": {"component_id": "clone_concierge", "module": "app.py", "test_file": "tests/test_app.py"},
    "greenco-concierge-evolution-test": {"component_id": "internal_test_service", "module": "internal_test_system.py", "test_file": "tests/test_internal_test_system.py"},
    "greenco-conversation-ai": {"component_id": "conversation_ai", "module": "greenco_conversation_ai.py", "test_file": "tests/test_greenco_conversation_ai.py"},
    "greenco-reasoning-core": {"component_id": "reasoning_core", "module": "greenco_reasoning_core.py", "test_file": "tests/test_greenco_reasoning_core.py"},
    "greenco-conversation-blend": {"component_id": "conversation_blend", "module": "greenco_conversation_blend.py", "test_file": "tests/test_greenco_conversation_blend.py"},
    "greenco-coordination-ai": {"component_id": "coordination_concierge_ai", "module": "concierge_coordination_ai.py", "test_file": "tests/test_concierge_coordination_ai.py"},
    "greenco-master-control": {"component_id": "master_control_and_concierge_ai", "module": "greenco_master_control.py", "test_file": "tests/test_greenco_master_control.py"},
    "greenco-program-evolution-ai": {"component_id": "evolver", "module": "program_evolution_ai.py", "test_file": "tests/test_program_evolution_ai.py"},
    "greenco-fix-coding-ai": {"component_id": "coder_and_repair_review", "module": "fix_coding_ai.py", "test_file": "tests/test_fix_coding_ai.py"},
    "greenco-program-creation-ai": {"component_id": "program_creation_ai", "module": "program_creation_ai.py", "test_file": "tests/test_program_creation_ai.py"},
    "greenco-librarian": {"component_id": "librarian_and_knowledge", "module": "librarian_orchestrator.py", "test_file": "tests/test_librarian_orchestrator.py"},
    "greenco-creator-agent": {"component_id": "creator_agent", "module": "creator_agent.py", "test_file": "tests/test_creator_agent.py"},
    "greenco-video-evolution-ai": {"component_id": "video_evolution_ai", "module": "video_evolution.py", "test_file": "tests/test_video_evolution.py"},
    "greenco-integration-deployment-ai": {"component_id": "integration_deployment_ai", "module": "integration_deployment_ai.py", "test_file": "tests/test_integration_deployment_ai.py"},
}


class AgentTestAccessError(ValueError):
    pass


def _requester(agent_id: str) -> str:
    if not isinstance(agent_id, str) or not _AGENT_ID.fullmatch(agent_id.strip()):
        raise AgentTestAccessError("A well-formed agent identifier is required; identity is attribution only.")
    return agent_id.strip()


def service_capabilities() -> dict:
    return {
        "service_version": VERSION,
        "available_to_active_agents": True,
        "capabilities": ["read_component_registry", "read_source_inventory",
                         "read_safety_invariants", "plan_offline_tests",
                         "run_offline_static_synthetic_and_simulated_suite", "read_agent_specific_test_profile", "append_agent_operation_log"],
        "unavailable_capabilities": ["protected_database_queries", "live_network_probes",
                                     "sandbox_execution", "production_matrix_mutation",
                                     "secret_access", "permission_changes", "deployment",
                                     "paid_infrastructure_changes"],
        "agent_identity_is_attribution_not_authorization": True,
        "network_accessed": False, "database_accessed": False,
    }


def list_components(agent_id: str) -> dict:
    requester = _requester(agent_id)
    return {"requester": requester, "service_version": VERSION,
            "components": deepcopy(list(test_system.COMPONENTS)),
            "registry_errors": test_system.validate_registry(), "access": "read_only"}


def plan_agent_tests(agent_id: str, component_id: str | None = None) -> dict:
    requester = _requester(agent_id)
    if component_id is not None:
        plan = test_system.plan_test_modes(component_id)
        modes = [mode for mode in plan.get("allowed_modes", []) if mode in _OFFLINE_PROFILES]
        return {"requester": requester, "component_id": component_id,
                "status": plan.get("status") if modes else "blocked",
                "allowed_modes": modes, "execution_authorized": False,
                "elevation_possible_from_agent_api": False}
    plans = {}
    for component in test_system.COMPONENTS:
        plan = test_system.plan_test_modes(component["id"])
        plans[component["id"]] = [mode for mode in plan.get("allowed_modes", [])
                                  if mode in _OFFLINE_PROFILES]
    return {"requester": requester, "status": "available", "component_plans": plans,
            "execution_authorized": False, "elevation_possible_from_agent_api": False}


def _trusted_root(repository_root) -> Path:
    root = Path(repository_root).resolve()
    if root != _TRUSTED_REPOSITORY_ROOT:
        raise AgentTestAccessError("Source inventory and tests are restricted to the Concierge repository root.")
    return root


def agent_test_profile(agent_id: str, repository_root) -> dict:
    """Return an AST-only source/test mapping for one registered AI."""
    requester = _requester(agent_id)
    root = _trusted_root(repository_root)
    target = AGENT_TEST_TARGETS.get(requester)
    if target is None:
        return {
            "requester": requester, "status": "blocked",
            "reason": "agent_has_no_registered_test_target",
            "execution_authorized": False,
        }
    source_path = (root / target["module"]).resolve()
    test_path = (root / target["test_file"]).resolve()
    if root not in source_path.parents or root not in test_path.parents:
        raise AgentTestAccessError("Registered test target escaped the repository root.")
    source_present = source_path.is_file()
    test_present = test_path.is_file()
    source_syntax = "not_checked"
    test_syntax = "not_checked"
    if source_present:
        try:
            ast.parse(source_path.read_text(encoding="utf-8"), filename=target["module"])
            source_syntax = "valid"
        except (SyntaxError, UnicodeError):
            source_syntax = "invalid"
    if test_present:
        try:
            ast.parse(test_path.read_text(encoding="utf-8"), filename=target["test_file"])
            test_syntax = "valid"
        except (SyntaxError, UnicodeError):
            test_syntax = "invalid"
    plan = test_system.plan_test_modes(target["component_id"])
    ready = source_present and test_present and source_syntax == "valid" and test_syntax == "valid"
    return {
        "requester": requester, "component_id": target["component_id"],
        "module": target["module"], "test_file": target["test_file"],
        "source_present": source_present, "test_present": test_present,
        "source_syntax": source_syntax, "test_syntax": test_syntax,
        "coverage_status": "source_and_test_ast_ready" if ready else "coverage_gap",
        "planned_modes": plan.get("allowed_modes", []),
        "execution_authorized": False, "network_accessed": False,
        "database_accessed": False, "project_code_executed": False,
    }


def assess_source_inventory(agent_id: str, repository_root) -> dict:
    requester = _requester(agent_id)
    report = test_system.build_system_assessment(_trusted_root(repository_root))
    return {"requester": requester, "assessment": report, "access": "read_only"}


def read_safety_invariants(agent_id: str, repository_root) -> dict:
    return assess_source_inventory(agent_id, repository_root)["assessment"]["safety_invariants"]


def run_shared_offline_suite(agent_id: str, repository_root) -> dict:
    requester = _requester(agent_id)
    result = test_system.run_offline_suite(_trusted_root(repository_root))
    result["requested_by_agent"] = requester
    result["access_service_version"] = VERSION
    result["execution_authorized"] = False
    # A run is not reported as passed until its evidence is durably recorded.
    try:
        import internal_test_ledger
        record = internal_test_ledger.record_test_run(
            actor_id=requester, status=result["status"],
            summary="Shared offline static, synthetic, and fake-adapter test suite",
            code_revision=__import__("os").environ.get("RENDER_GIT_COMMIT"),
            environment_id=__import__("os").environ.get("RENDER_SERVICE_ID") or "local",
            profile=result.get("suite", "offline_static_synthetic_simulation"),
            details=result.get("summary", {}),
        )
        result["ledger_status"] = "persisted"
        result["ledger"] = record
    except Exception as exc:
        result["ledger_status"] = "unavailable"
        result["ledger_error_type"] = type(exc).__name__
        result["status"] = "inconclusive"
    return result


def record_agent_operation(agent_id: str, component_id: str, summary: str,
                           status: str = "completed", details: dict | None = None) -> dict:
    """Append a redacted agent operation to the shared audit ledger."""
    requester = _requester(agent_id)
    if not isinstance(component_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,119}", component_id):
        raise AgentTestAccessError("A valid component identifier is required.")
    import internal_test_ledger
    return internal_test_ledger.record_agent_operation(
        actor_id=requester, component_id=component_id,
        summary=str(summary)[:500], status=status, details=details,
    )
