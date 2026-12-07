"""Shared, fail-closed agent interface to GreenCo's internal test service.

Every active agent may import this module. Agent identity is attribution only;
it is never an authentication credential or a source of elevated authority.
The shared service exposes offline inventory, test planning, and static /
synthetic checks only. Protected probes and execution remain owner-gated by
separate runtime controls and are intentionally unavailable through this API.
"""
from __future__ import annotations

import re
from copy import deepcopy
from pathlib import Path
from typing import Optional

import internal_test_system as test_system

VERSION = "greenco-agent-test-access/0.1.0"
_AGENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
_OFFLINE_PROFILES = frozenset({"static", "synthetic"})
_TRUSTED_REPOSITORY_ROOT = Path(__file__).resolve().parent


class AgentTestAccessError(ValueError):
    """Raised when an agent requests an unsupported test operation."""


def _requester(agent_id: str) -> str:
    if not isinstance(agent_id, str) or not _AGENT_ID.fullmatch(agent_id.strip()):
        raise AgentTestAccessError("A well-formed agent identifier is required; identity is attribution only.")
    return agent_id.strip()


def service_capabilities() -> dict:
    """Describe the shared interface without accessing external resources."""
    return {
        "service_version": VERSION,
        "available_to_active_agents": True,
        "capabilities": [
            "read_component_registry",
            "read_source_inventory",
            "read_safety_invariants",
            "plan_offline_tests",
            "run_offline_static_and_synthetic_suite",
            "read_safety_invariants",
        ],
        "unavailable_capabilities": [
            "protected_database_queries",
            "live_network_probes",
            "sandbox_execution",
            "production_matrix_mutation",
            "secret_access",
            "permission_changes",
            "deployment",
            "paid_infrastructure_changes",
        ],
        "agent_identity_is_attribution_not_authorization": True,
        "network_accessed": False,
        "database_accessed": False,
    }


def list_components(agent_id: str) -> dict:
    """Return the shared component registry for any valid agent identity."""
    requester = _requester(agent_id)
    return {
        "requester": requester,
        "service_version": VERSION,
        "components": deepcopy(list(test_system.COMPONENTS)),
        "registry_errors": test_system.validate_registry(),
        "access": "read_only",
    }


def plan_agent_tests(agent_id: str, component_id: Optional[str] = None) -> dict:
    """Plan only non-privileged test profiles; agent requests cannot elevate access."""
    requester = _requester(agent_id)
    if component_id is not None:
        plan = test_system.plan_test_modes(component_id)
        modes = [mode for mode in plan.get("allowed_modes", []) if mode in _OFFLINE_PROFILES]
        return {
            "requester": requester,
            "component_id": component_id,
            "status": plan.get("status") if modes else "blocked",
            "allowed_modes": modes,
            "execution_authorized": False,
            "elevation_possible_from_agent_api": False,
        }

    plans = {}
    for component in test_system.COMPONENTS:
        plan = test_system.plan_test_modes(component["id"])
        plans[component["id"]] = [
            mode for mode in plan.get("allowed_modes", []) if mode in _OFFLINE_PROFILES
        ]
    return {
        "requester": requester,
        "status": "available",
        "component_plans": plans,
        "execution_authorized": False,
        "elevation_possible_from_agent_api": False,
    }


def assess_source_inventory(agent_id: str, repository_root) -> dict:
    """Return repository inventory and safety metadata for the trusted source tree only."""
    requester = _requester(agent_id)
    root = Path(repository_root).resolve()
    if root != _TRUSTED_REPOSITORY_ROOT:
        raise AgentTestAccessError("Source inventory is restricted to the Concierge repository root.")
    report = test_system.build_system_assessment(root)
    return {"requester": requester, "assessment": report, "access": "read_only"}


def read_safety_invariants(agent_id: str, repository_root) -> dict:
    """Return the shared system's declared non-mutation invariants."""
    report = assess_source_inventory(agent_id, repository_root)
    return report["assessment"]["safety_invariants"]


def run_shared_offline_suite(agent_id: str, repository_root) -> dict:
    """Run the bounded offline suite; never imports project modules or uses DB/network."""
    requester = _requester(agent_id)
    root = Path(repository_root).resolve()
    if root != _TRUSTED_REPOSITORY_ROOT:
        raise AgentTestAccessError("Offline tests are restricted to the Concierge repository root.")
    result = test_system.run_offline_suite(root)
    result["requested_by_agent"] = requester
    result["access_service_version"] = VERSION
    result["execution_authorized"] = False
    return result


def evolver_test_snapshot(repository_root) -> dict:
    """Evolver adapter: compact shared-system view plus its offline check evidence."""
    root = Path(repository_root).resolve()
    if root != _TRUSTED_REPOSITORY_ROOT:
        raise AgentTestAccessError("Evolver tests are restricted to the Concierge repository root.")
    assessment = test_system.build_system_assessment(root)
    suite = test_system.run_offline_suite(root)
    return {
        "service_version": VERSION,
        "assessment_status": assessment["overall_status"],
        "component_count": assessment["inventory"]["component_count"],
        "source_module_count": assessment["source_module_count"],
        "unclassified_source_modules": assessment["unclassified_source_modules"],
        "offline_suite_status": suite["status"],
        "offline_suite_summary": suite["summary"],
        "safety": suite["safety"],
        "evidence": "Local source inventory, AST parsing, and synthetic policy checks only; no live network, database, model, sandbox, or Matrix access.",
        "deployment_verified": False,
        "protected_runtime_verified": False,
    }
