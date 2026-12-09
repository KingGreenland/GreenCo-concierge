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

VERSION = "greenco-agent-test-access/0.4.0"
_AGENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
_OFFLINE_PROFILES = frozenset({"static", "synthetic"})
_TRUSTED_REPOSITORY_ROOT = Path(__file__).resolve().parent


class AgentTestAccessError(ValueError):
    """Raised when an agent requests an unsupported test operation."""


def _record_agent_event(agent_id: str, event_type: str, metadata=None, *, severity="info", correlation_id=None):
    try:
        import greenco_operational_log
        return greenco_operational_log.record_event(
            agent_id, event_type, severity=severity,
            correlation_id=correlation_id, metadata=metadata or {},
        )
    except Exception:
        return {"recorded": False, "durable": False, "sink": "unavailable"}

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
            "append_only_test_run_evidence_index",
            "route_database_worker_surface_inventory",
            "program_source_inventory",
            "allowlisted_program_source_read",
            "static_project_review",
            "hash_pinned_change_proposals",
            "owner_approval_gated_durable_program_proposal_submission",
            "qualification_campaign_preflight",
            "portable_bundle_integrity_verification",
            "agent_knowledge_retrieval",
            "agent_knowledge_pending_review_proposals",
            "agent_knowledge_proposal_review_queue",
            "knowledge_catalog_category_proposals",
            "knowledge_catalog_owner_approved_activation",
            "knowledge_catalog_owner_approved_retirement",
            "run_own_agent_profile_contract",
        ],
        "unavailable_capabilities": [
            "protected_database_queries",
            "live_network_probes",
            "sandbox_execution",
            "production_matrix_mutation",
            "secret_access",
            "permission_changes",
            "deployment",
            "repository_write",
            "git_commit_or_pull_request",
            "source_execution",
            "paid_infrastructure_changes",
        ],
        "agent_identity_is_attribution_not_authorization": True,
        "network_accessed": False,
        "database_accessed": False,
        "operational_log": __import__("greenco_operational_log").operational_log_status(),
        "program_workbench": "read_review_and_owner_approval_gated_proposal_only",
        "durable_proposal_persistence": "clone_database_write_gate_required",
    }


def list_components(agent_id: str) -> dict:
    """Return the shared component registry for any valid agent identity."""
    requester = _requester(agent_id)
    _record_agent_event(requester, "internal_test.component_registry_read")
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
    _record_agent_event(requester, "internal_test.plan_requested", {"component_id": component_id})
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
    _record_agent_event(requester, "internal_test.source_inventory_assessed", {
        "assessment_status": report.get("overall_status"),
        "component_count": report.get("inventory", {}).get("component_count"),
    })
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
    _record_agent_event(requester, "internal_test.offline_suite_completed", {
        "status": result.get("status"),
        "test_count": result.get("summary", {}).get("total"),
    })
    return result


def evolver_test_snapshot(repository_root) -> dict:
    """Evolver adapter: compact shared-system view plus its offline check evidence."""
    root = Path(repository_root).resolve()
    if root != _TRUSTED_REPOSITORY_ROOT:
        raise AgentTestAccessError("Evolver tests are restricted to the Concierge repository root.")
    assessment = test_system.build_system_assessment(root)
    suite = test_system.run_offline_suite(root)
    _record_agent_event("greenco-program-evolution-ai", "internal_test.evolver_snapshot_completed", {
        "assessment_status": assessment.get("overall_status"),
        "offline_suite_status": suite.get("status"),
    })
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


class AgentTestAccess:
    """Per-agent facade over the shared fail-closed test service.

    Each agent receives its own facade instance and attribution identity. The
    underlying offline service is stateless; this object grants no extra rights.
    """

    def __init__(self, agent_id: str):
        self.agent_id = _requester(agent_id)
        self.service_version = VERSION
        self.operational_log = create_agent_log(self.agent_id)

    def record_operational_event(self, event_type: str, *, severity="info", metadata=None):
        """Append a sanitized event only to this agent's own stream."""
        return self.operational_log.record(
            event_type, severity=severity, actor_id=self.agent_id, metadata=metadata,
        )

    def read_own_operating_log(self, *, limit=100):
        """Read only this agent's local or isolation-approved operating stream."""
        return self.operational_log.read(limit=limit)

    def service_capabilities(self) -> dict:
        return service_capabilities()

    def list_components(self) -> dict:
        return list_components(self.agent_id)

    def plan_tests(self, component_id: Optional[str] = None) -> dict:
        return plan_agent_tests(self.agent_id, component_id)

    def assess_source_inventory(self, repository_root) -> dict:
        return assess_source_inventory(self.agent_id, repository_root)

    def read_safety_invariants(self, repository_root) -> dict:
        return read_safety_invariants(self.agent_id, repository_root)

    def run_offline_suite(self, repository_root) -> dict:
        return run_shared_offline_suite(self.agent_id, repository_root)

    def run_agent_profile_check(self) -> dict:
        """Run the deterministic contract check assigned to this agent identity."""
        import greenco_agent_profile_checks
        result = greenco_agent_profile_checks.run_profile_check(self.agent_id)
        self.record_operational_event(
            "agent_profile_contract.completed",
            severity="info" if result.get("passed") is True else "error",
            metadata={
                "profile": result.get("profile"),
                "passed": result.get("passed") is True,
                "detail": result.get("detail", "")[:220],
                "evidence": result.get("evidence", {}),
                "source_execution": False,
                "deployment_performed": False,
            },
        )
        return result

    def evolver_test_snapshot(self, repository_root) -> dict:
        if self.agent_id != "greenco-program-evolution-ai":
            raise AgentTestAccessError("The Evolver snapshot adapter is reserved for the Evolver test identity.")
        return evolver_test_snapshot(repository_root)


    def knowledge_capabilities(self) -> dict:
        """Describe this agent's bounded Matrix and taxonomy interface."""
        import greenco_agent_knowledge as knowledge
        capabilities = knowledge.knowledge_write_capabilities(self.agent_id)
        capabilities["catalog_categories"] = {
            "proposal_allowed": True,
            "activation_requires_owner_approved_work_order": True,
            "retirement_requires_owner_approved_work_order": True,
            "physical_delete_allowed": False,
            "librarian_review_role": "greenco-librarian",
        }
        return capabilities

    def draw_knowledge(self, task: str, *, limit: int = 5) -> dict:
        """Retrieve bounded, reference-only excerpts for this agent from the Clone Matrix."""
        import greenco_agent_knowledge as knowledge
        result = knowledge.draw_for_agent(self.agent_id, task, limit=limit)
        _record_agent_event(self.agent_id, "agent_knowledge.draw_completed", {
            "result_count": result.get("result_count", 0),
            "language_foundation_count": len(result.get("language_foundation", [])) if isinstance(result.get("language_foundation"), list) else 0,
            "retrieval_mode": result.get("retrieval_mode"),
            "knowledge_state": result.get("knowledge_state"),
        })
        return result

    def propose_knowledge(self, title: str, body: str, *, topic_keys, source_refs) -> dict:
        """Submit a text-only knowledge draft; Librarian review is required before publication."""
        import greenco_agent_knowledge as knowledge
        result = knowledge.propose_knowledge_for_agent(
            self.agent_id, title, body, topic_keys=topic_keys, source_refs=source_refs,
        )
        _record_agent_event(self.agent_id, "agent_knowledge.proposal_submitted", {
            "status": result.get("status"),
            "proposal_id": result.get("proposal_id"),
            "published": result.get("published", False),
        })
        return result

    def list_knowledge_proposals(self, *, limit: int = 20) -> dict:
        """List this agent's own drafts; Librarian and Clone Control can review all."""
        import greenco_agent_knowledge as knowledge
        result = knowledge.list_knowledge_proposals_for_agent(self.agent_id, limit=limit)
        _record_agent_event(self.agent_id, "agent_knowledge.proposals_listed", {
            "status": result.get("status"),
            "result_count": len(result.get("proposals", [])),
            "review_scope": result.get("review_scope"),
        })
        return result

    def propose_knowledge_category(self, title: str, *, parent_slug=None, description: str = "") -> dict:
        """Propose a taxonomy section; proposals do not activate or move documents."""
        import database
        if not database.database_writes_enabled():
            return {"status": "blocked", "reason": "clone_database_isolation_not_verified", "activated": False}
        import greenco_knowledge_catalog as catalog
        result = catalog.create_category(
            title, parent_slug=parent_slug, description=description,
            requested_by=self.agent_id, approve=False,
        )
        _record_agent_event(self.agent_id, "knowledge_catalog.category_proposed", {
            "slug": result.get("slug"), "status": result.get("status"),
        })
        return result

    def activate_knowledge_category(self, title: str, *, approved_by: str, approval_ref: str,
                                    parent_slug=None, description: str = "") -> dict:
        """Librarian-only activation backed by a matching owner-approved work order."""
        if self.agent_id != "greenco-librarian":
            return {"status": "blocked", "reason": "librarian_role_required", "activated": False}
        import database
        if not database.database_writes_enabled():
            return {"status": "blocked", "reason": "clone_database_isolation_not_verified", "activated": False}
        import greenco_knowledge_catalog as catalog
        result = catalog.create_category(
            title, parent_slug=parent_slug, description=description,
            requested_by=self.agent_id, approve=True,
            approved_by=approved_by, approval_ref=approval_ref,
        )
        _record_agent_event(self.agent_id, "knowledge_catalog.category_activated", {
            "slug": result.get("slug"), "status": result.get("status"),
            "approval_ref": approval_ref,
        })
        return result

    def retire_knowledge_category(self, slug: str, *, approved_by: str, approval_ref: str) -> dict:
        """Retire (never physically delete) a section after owner approval and child reconciliation."""
        if self.agent_id != "greenco-librarian":
            return {"status": "blocked", "reason": "librarian_role_required", "physical_delete": False}
        import database
        if not database.database_writes_enabled():
            return {"status": "blocked", "reason": "clone_database_isolation_not_verified", "physical_delete": False}
        import greenco_knowledge_catalog as catalog
        result = catalog.retire_category(
            slug, approved_by=approved_by, approval_ref=approval_ref,
            requested_by=self.agent_id,
        )
        _record_agent_event(self.agent_id, "knowledge_catalog.category_retired", {
            "slug": result.get("slug"), "status": result.get("status"),
            "physical_delete": result.get("physical_delete", False),
            "approval_ref": approval_ref,
        })
        return result

    def runtime_surface_inventory(self, repository_root=None) -> dict:
        """Read static HTTP route, database-table, and worker surfaces with candidate test references."""
        import internal_runtime_surface_inventory as inventory
        root = repository_root or Path(__file__).resolve().parent
        report = inventory.discover_runtime_surface_inventory(root)
        _record_agent_event(self.agent_id, "internal_test.runtime_surface_inventory_read", {
            "route_count": report["counts"]["routes"],
            "database_table_count": report["counts"]["database_tables"],
            "worker_surface_count": report["counts"]["worker_surfaces"],
            "coverage_status": report["coverage_status"],
        })
        return report

    def record_test_run(self, run_kind: str, report: dict, *, context=None) -> dict:
        """Append a redacted, hash-bound test result record to this agent's own log stream."""
        import internal_test_result_ledger as ledger
        return ledger.record_test_run(
            run_kind, report, context=context, system_id=self.agent_id,
        )

    def program_workbench_capabilities(self) -> dict:
        import greenco_program_workbench as workbench
        return workbench.capabilities()

    def program_source_inventory(self, repository_root=None) -> dict:
        import greenco_program_workbench as workbench
        result = workbench.inventory(self.agent_id, repository_root)
        _record_agent_event(self.agent_id, "program_workbench.inventory_read", {
            "file_count": result["file_count"],
            "truncated": result["truncated"],
        })
        return result

    def read_program_source(self, relative_path: str, repository_root=None) -> dict:
        import greenco_program_workbench as workbench
        result = workbench.read_source(self.agent_id, relative_path, repository_root)
        _record_agent_event(self.agent_id, "program_workbench.source_read", {
            "path": result["path"],
            "sha256": result["sha256"],
            "size_bytes": result["size_bytes"],
        })
        return result

    def review_program_project(self, files, *, title="Clone source review", project_context="") -> dict:
        import greenco_program_workbench as workbench
        result = workbench.review_project(
            self.agent_id, files, title=title, project_context=project_context,
        )
        _record_agent_event(self.agent_id, "program_workbench.project_reviewed", {
            "file_count": result.get("file_count"),
            "finding_count": result.get("finding_count"),
            "status": result.get("status"),
        })
        return result

    def propose_program_changes(self, changes, repository_root=None) -> dict:
        import greenco_program_workbench as workbench
        result = workbench.propose_changes(self.agent_id, changes, repository_root)
        _record_agent_event(self.agent_id, "program_workbench.change_proposed", {
            "proposal_id": result["proposal_id"],
            "file_count": result["file_count"],
            "requires_owner_review": True,
        })
        return result

    def submit_program_change_proposal(self, changes, repository_root=None) -> dict:
        """Persist a hash-pinned proposal as an approval-blocked Clone work order."""
        import greenco_program_workbench as workbench
        import greenco_program_proposal_store as proposal_store
        proposal = workbench.propose_changes(self.agent_id, changes, repository_root)
        persistence = proposal_store.persist_proposal(proposal, self.agent_id)
        proposal["persistence"] = persistence
        _record_agent_event(self.agent_id, "program_workbench.proposal_submission", {
            "proposal_id": proposal.get("proposal_id"),
            "persistence_status": persistence.get("status"),
            "persisted": persistence.get("persisted") is True,
            "work_order_id": persistence.get("work_order_id"),
            "source_mutated": False,
        })
        return proposal

    def verify_portable_bundle(self, repository_root=None) -> dict:
        from scripts.verify_clone_bundle import verify_bundle
        root = repository_root or Path(__file__).resolve().parent
        report = verify_bundle(root)
        _record_agent_event(self.agent_id, "program_workbench.bundle_integrity_checked", {
            "integrity_passed": report.get("integrity_passed"),
            "release_ready": report.get("release_ready"),
            "verified_file_count": report.get("verified_file_count"),
        })
        return report

    def recovery_snapshot(self, repository_root=None) -> dict:
        import internal_recovery_controller as recovery
        return recovery.build_recovery_snapshot(repository_root, requester=self.agent_id)

    def plan_recovery(self, failure_code: str, repository_root=None) -> dict:
        import internal_recovery_controller as recovery
        return recovery.plan_recovery(failure_code, repository_root, requester=self.agent_id)

    def run_recovery_drill(self, repository_root=None) -> dict:
        import internal_recovery_controller as recovery
        return recovery.run_synthetic_recovery_drill(repository_root, requester=self.agent_id)

    def recovery_manifest(self, repository_root=None) -> dict:
        import internal_recovery_controller as recovery
        return recovery.recovery_manifest(repository_root)


def create_agent_access(agent_id: str) -> AgentTestAccess:
    """Create a distinct, non-privileged test-access facade for one agent."""
    return AgentTestAccess(agent_id)


def create_agent_log(agent_id: str):
    """Return an agent-scoped operational log writer/reader with local-first storage."""
    import greenco_operational_log
    return greenco_operational_log.create_system_log(_requester(agent_id))


def bind_loaded_modules(modules, repository_root=None) -> list[str]:
    """Attach independent facades to already-loaded modules inside this source tree."""
    root = Path(repository_root or _TRUSTED_REPOSITORY_ROOT).resolve()
    if root != _TRUSTED_REPOSITORY_ROOT:
        raise AgentTestAccessError("Module binding is restricted to the Concierge repository root.")
    bound = []
    for module_name, module in tuple(modules.items()):
        module_path = getattr(module, "__file__", None)
        if not module_path:
            continue
        try:
            resolved = Path(module_path).resolve()
            if root not in resolved.parents or resolved.is_symlink():
                continue
            safe_name = re.sub(r"[^A-Za-z0-9._:-]", "-", str(module_name))[:60] or "unknown"
            module_log_id = "greenco-module-" + safe_name
            setattr(module, "internal_test_access", create_agent_access(module_log_id))
            module_log = create_agent_log(module_log_id)
            setattr(module, "operational_log", module_log)
            module_log.record("module.bound", metadata={
                "module_name": str(module_name)[:120],
                "test_access_version": VERSION,
            })
            bound.append(str(module_name))
        except (OSError, TypeError, ValueError):
            continue
    return sorted(set(bound))
