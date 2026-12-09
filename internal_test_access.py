"""Shared, fail-closed agent interface to GreenCo's internal test service.

Every active agent may import this module. Agent identity is attribution only;
it is never an authentication credential or a source of elevated authority.
The shared service exposes offline inventory, test planning, and static /
synthetic checks only. Protected probes and execution remain owner-gated by
separate runtime controls and are intentionally unavailable through this API.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from copy import deepcopy
from pathlib import Path
from typing import Optional

import internal_test_system as test_system

VERSION = "greenco-agent-test-access/0.2.0"
_AGENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
_OFFLINE_PROFILES = frozenset({"static", "synthetic"})
_TRUSTED_REPOSITORY_ROOT = Path(__file__).resolve().parent


class AgentTestAccessError(ValueError):
    """Raised when an agent requests an unsupported test operation."""


CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
_LOCAL_LOG_ROOT = Path(tempfile.gettempdir()) / "greenco-clone-agent-logs"
_LOCAL_LOG_LOCK = threading.Lock()
_LOCAL_LOG_MAX_BYTES = 1_000_000
_LOCAL_LOG_KEEP_LINES = 500


def _database_log_isolation_verified() -> bool:
    return (
        os.environ.get("RENDER_SERVICE_ID", "").strip() == CLONE_SERVICE_ID
        and os.environ.get("GREENCO_CLONE_DB_ISOLATED", "").strip().lower() == "true"
    )


def _local_log_path(agent_id: str) -> Path:
    safe_id = _requester(agent_id)
    root = _LOCAL_LOG_ROOT
    if root.is_symlink():
        raise AgentTestAccessError("Local operating-log directory cannot be a symlink.")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = root / (safe_id + ".jsonl")
    if path.is_symlink():
        raise AgentTestAccessError("Local operating-log file cannot be a symlink.")
    return path


def _append_local_agent_event(agent_id: str, event_type: str, metadata=None,
                              severity: str = "info", correlation_id=None) -> dict:
    if not isinstance(event_type, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,120}", event_type):
        raise AgentTestAccessError("A valid operating-log event type is required.")
    if severity not in {"info", "warning", "error", "critical"}:
        raise AgentTestAccessError("Unsupported operating-log severity.")
    import greenco_operational_log
    safe_metadata = greenco_operational_log.sanitize_metadata(metadata or {})
    event = {
        "event_id": str(uuid.uuid4()),
        "system_id": _requester(agent_id),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "severity": severity,
        "actor_id": _requester(agent_id),
        "correlation_id": str(correlation_id)[:120] if correlation_id else None,
        "metadata": safe_metadata,
        "sink": "local_file",
        "durable": False,
    }
    path = _local_log_path(agent_id)
    with _LOCAL_LOG_LOCK:
        if path.exists() and path.stat().st_size > _LOCAL_LOG_MAX_BYTES:
            try:
                lines = path.read_text(encoding="utf-8").splitlines()[-_LOCAL_LOG_KEEP_LINES:]
                temp_path = path.with_suffix(".jsonl.tmp")
                temp_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
                os.replace(temp_path, path)
            except OSError:
                pass
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    return {
        "recorded": True, "durable": False, "system_id": event["system_id"],
        "event_id": event["event_id"], "sink": "local_file",
        "reason": "clone_database_isolation_not_verified",
    }


def _record_agent_event(agent_id: str, event_type: str, metadata=None, *, severity="info", correlation_id=None):
    if _database_log_isolation_verified():
        try:
            import greenco_operational_log
            return greenco_operational_log.record_event(agent_id, event_type, severity=severity, correlation_id=correlation_id, metadata=metadata or {})
        except Exception:
            pass
    try:
        return _append_local_agent_event(agent_id, event_type, metadata, severity=severity, correlation_id=correlation_id)
    except Exception:
        return {"recorded": False, "durable": False, "sink": "unavailable"}


def _read_agent_events(agent_id: str, limit: int = 100) -> list[dict]:
    limit = max(1, min(int(limit), 500))
    if _database_log_isolation_verified():
        try:
            import greenco_operational_log
            return greenco_operational_log.read_events(agent_id, limit=limit)
        except Exception:
            pass
    path = _local_log_path(agent_id)
    if not path.is_file():
        return []
    with _LOCAL_LOG_LOCK:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()[-limit:]
        except OSError:
            return []
    events = []
    for line in lines:
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if item.get("system_id") == agent_id:
            events.append(item)
    return events


class LocalAgentOperationalLog:
    """Per-agent log facade: local-only until Clone database isolation is proven."""

    def __init__(self, system_id: str):
        self.system_id = _requester(system_id)

    def record(self, event_type: str, *, severity="info", actor_id=None,
               correlation_id=None, metadata=None):
        return _record_agent_event(self.system_id, event_type, metadata=metadata, severity=severity, correlation_id=correlation_id)

    def read(self, *, limit=100):
        return _read_agent_events(self.system_id, limit=limit)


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
            "program_source_inventory",
            "allowlisted_program_source_read",
            "static_project_review",
            "hash_pinned_change_proposals",
            "portable_bundle_integrity_verification",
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
        "operational_log_sink": "clone_database" if _database_log_isolation_verified() else "local_ephemeral_file",
        "database_log_writes_enabled": _database_log_isolation_verified(),
        "program_workbench": "read_and_propose_only",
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
        self.operational_log = LocalAgentOperationalLog(self.agent_id)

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

    def evolver_test_snapshot(self, repository_root) -> dict:
        if self.agent_id != "greenco-program-evolution-ai":
            raise AgentTestAccessError("The Evolver snapshot adapter is reserved for the Evolver test identity.")
        return evolver_test_snapshot(repository_root)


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
    """Return an agent-scoped operational log writer/reader."""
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
