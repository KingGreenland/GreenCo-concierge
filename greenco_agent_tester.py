"""Independent, per-agent self-testing runtimes.

Each service-level AI creates its own AgentTester instance. Instances do not
share execution locks, queues, mutable result history, or availability state.
The site-level acceptance tester is intentionally outside this module.
"""
from __future__ import annotations

import threading
from copy import deepcopy
from collections import deque
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Callable, Mapping, Any

import greenco_operational_log as operational_log

TESTER_CONTRACT_VERSION = 1

READY = "ready"
BUSY = "busy"
OFFLINE = "offline"
DEGRADED = "degraded"

SERVICE_TESTER_PROFILES = {
    "greenco-program-evolution-ai": "evolution_integrity",
    "greenco-fix-coding-ai": "code_validation",
    "greenco-program-creation-ai": "program_readiness",
    "greenco-filing-system-clone": "knowledge_integrity",
    "greenco-concierge-evolution-test": "conversation_coordination",
    "greenco-conversation-ai": "conversation_quality",
    "greenco-reasoning-core": "reasoning_integrity",
    "greenco-conversation-blend": "conversation_blend_integrity",
    "greenco-clone-control": "clone_control_integrity",
    "greenco-creator-agent": "creator_integrity",
    "greenco-video-evolution-ai": "video_evolution_integrity",
    "greenco-integration-deployment-ai": "integration_deployment_integrity",
    "greenco-knowledge-research-worker": "knowledge_research_integrity",
}


class AgentTesterError(ValueError):
    """Raised when a per-agent tester is configured incorrectly."""


def _tester_identity_check(context: Mapping[str, Any]) -> bool:
    return bool(context.get("ai_id"))


class AgentTester:
    """A private test runner owned by one service-level AI."""

    def __init__(self, ai_id: str, profile: str, history_limit: int = 100):
        if not isinstance(ai_id, str) or not ai_id.strip():
            raise AgentTesterError("ai_id is required")
        if not isinstance(profile, str) or not profile.strip():
            raise AgentTesterError("profile is required")
        if isinstance(history_limit, bool) or not isinstance(history_limit, int) or history_limit < 1:
            raise AgentTesterError("history_limit must be a positive integer")
        self.ai_id = ai_id.strip()
        self.profile = profile.strip()
        self.contract_version = TESTER_CONTRACT_VERSION
        self.overlay_version = None
        self._checks: dict[str, Callable[[Mapping[str, Any]], Any]] = {
            "tester_identity": _tester_identity_check,
        }
        self._history = deque(maxlen=history_limit)
        self._run_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._state = READY
        self._last_run = None
        self._audit_log_state = "not_attempted"
        self._audit_log_error_type = None

    @property
    def state(self) -> str:
        with self._state_lock:
            return self._state

    @property
    def ready(self) -> bool:
        return self.state == READY

    def register_check(self, name: str, check: Callable[[Mapping[str, Any]], Any]) -> None:
        if not isinstance(name, str) or not name.strip():
            raise AgentTesterError("check name is required")
        if not callable(check):
            raise AgentTesterError("check must be callable")
        name = name.strip()
        with self._state_lock:
            if self._state == BUSY:
                raise AgentTesterError("cannot change checks while this tester is busy")
            if name in self._checks:
                raise AgentTesterError("check already registered")
            self._checks[name] = check
            if self._state == DEGRADED and self._checks:
                self._state = READY
        # Tester capability installation is an in-memory operation. A gated or
        # unavailable audit sink must not roll back a successful local registration.
        try:
            audit = operational_log.record_event(
                self.ai_id, "tester.check_registered",
                metadata={"check_name": name, "profile": self.profile},
            )
            self._audit_log_state = (
                "recorded" if isinstance(audit, dict) and audit.get("recorded") is True
                else "unavailable"
            )
            self._audit_log_error_type = (
                None if self._audit_log_state == "recorded"
                else (audit.get("error_code") if isinstance(audit, dict) else "audit_result_unavailable")
            )
        except Exception as exc:
            self._audit_log_state = "unavailable"
            self._audit_log_error_type = type(exc).__name__

    def set_offline(self, note: str = "tester disabled") -> None:
        with self._state_lock:
            if self._state == BUSY:
                raise AgentTesterError("cannot take a running tester offline")
            self._state = OFFLINE
            self._last_run = {"note": str(note)[:240]}
        operational_log.record_event(
            self.ai_id, "tester.set_offline", severity="warning",
            metadata={"note": str(note)[:160]},
        )

    def set_ready(self) -> None:
        with self._state_lock:
            if self._state == BUSY:
                raise AgentTesterError("tester is busy")
            self._state = READY
        operational_log.record_event(self.ai_id, "tester.set_ready")

    def run(self, context: Mapping[str, Any] | None = None, *,
            synchronize: bool = True) -> dict[str, Any]:
        # Interactive single-agent runs reconcile by default; batch audits synchronize once up front.
        own_sync = None
        if synchronize:
            from greenco_system_maintenance import synchronize_registered_testers
            synchronization = synchronize_registered_testers()
            own_sync = next(
                (row for row in synchronization if row.get("ai_id") == self.ai_id),
                None,
            )
        operational_log.record_event(
            self.ai_id, "agent_test.requested",
            metadata={"profile": self.profile, "overlay_version": self.overlay_version},
        )
        if not self._run_lock.acquire(blocking=False):
            operational_log.record_event(
                self.ai_id, "agent_test.rejected", severity="warning",
                metadata={"reason": "tester_busy", "profile": self.profile},
            )
            return {
                "ai_id": self.ai_id,
                "profile": self.profile,
                "state": BUSY,
                "accepted": False,
                "reason": "this agent's tester is already running a check",
                "results": [],
            }
        try:
            with self._state_lock:
                if self._state == OFFLINE:
                    operational_log.record_event(
                        self.ai_id, "agent_test.rejected", severity="warning",
                        metadata={"reason": "tester_offline", "profile": self.profile},
                    )
                    return {
                        "ai_id": self.ai_id, "profile": self.profile,
                        "state": OFFLINE, "accepted": False,
                        "reason": "tester is offline", "results": [],
                    }
                self._state = BUSY
                checks = tuple(self._checks.items())

            supplied = dict(context or {})
            supplied["ai_id"] = self.ai_id
            supplied["profile"] = self.profile
            safe_context = MappingProxyType(supplied)
            results = []
            if own_sync and own_sync.get("upgrade_pending"):
                results.append({
                    "check": "system_overlay_synchronization",
                    "status": "error",
                    "detail": own_sync.get("error_code", "overlay_upgrade_pending"),
                })
            for name, check in checks:
                try:
                    outcome = check(safe_context)
                    passed = outcome is not False
                    results.append({
                        "check": name,
                        "status": "passed" if passed else "failed",
                        "detail": "check completed" if outcome is True or outcome is None
                                  else (str(outcome)[:240] if passed else "check returned false"),
                    })
                except Exception as exc:  # keep exception text out of persistent diagnostics
                    results.append({
                        "check": name,
                        "status": "error",
                        "detail": type(exc).__name__,
                    })

            failed = any(item["status"] != "passed" for item in results)
            finished_state = DEGRADED if failed or not results else READY
            report = {
                "ai_id": self.ai_id,
                "profile": self.profile,
                "state": finished_state,
                "accepted": True,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "results": results,
                "passed": sum(item["status"] == "passed" for item in results),
                "failed": sum(item["status"] != "passed" for item in results),
            }
            with self._state_lock:
                self._state = finished_state
                self._last_run = deepcopy(report)
                self._history.append(deepcopy(report))
            operational_log.record_event(
                self.ai_id, "agent_test.completed",
                severity="warning" if failed else "info",
                metadata={
                    "profile": self.profile,
                    "state": finished_state,
                    "passed": report["passed"],
                    "failed": report["failed"],
                    "check_count": len(results),
                },
            )
            return deepcopy(report)
        finally:
            self._run_lock.release()

    def status(self) -> dict[str, Any]:
        with self._state_lock:
            return {
                "ai_id": self.ai_id,
                "profile": self.profile,
                "state": self._state,
                "ready": self._state == READY,
                "check_count": len(self._checks),
                "last_run": deepcopy(self._last_run),
                "history_count": len(self._history),
                "audit_log_state": self._audit_log_state,
                "audit_log_error_type": self._audit_log_error_type,
            }

    def history(self) -> list[dict[str, Any]]:
        with self._state_lock:
            return deepcopy(list(self._history))


def run_tester_batch(testers: dict[str, AgentTester], context: dict | None = None) -> dict:
    """Run each registered tester independently without global overlay synchronization."""
    shared_context = dict(context or {})
    results = []
    for ai_id, tester in sorted(testers.items()):
        report = tester.run({**shared_context, "ai_id": ai_id}, synchronize=False)
        results.append({
            "ai_id": ai_id,
            "accepted": report.get("accepted") is True and report.get("state") == READY and int(report.get("failed", 0)) == 0,
            "state": report.get("state"),
            "passed": int(report.get("passed", 0)),
            "failed": int(report.get("failed", 0)),
        })
    passed = sum(1 for row in results if row["accepted"])
    failed = len(results) - passed
    return {
        "status": "passed" if failed == 0 else "degraded",
        "tester_count": len(results),
        "passed": passed,
        "failed": failed,
        "results": results,
        "network_accessed": False,
        "database_writes_performed": False,
    }


def create_agent_tester(ai_id: str, profile: str | None = None) -> AgentTester:
    """Create a fresh tester instance; never returns a shared singleton."""
    if profile is None:
        try:
            profile = SERVICE_TESTER_PROFILES[ai_id]
        except KeyError as exc:
            raise AgentTesterError("no standard tester profile for this AI") from exc
    return AgentTester(ai_id, profile)
