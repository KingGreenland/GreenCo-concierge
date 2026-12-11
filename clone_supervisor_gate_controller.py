"""Clone-only supervisory gate controller for guarded test windows.

This controller coordinates registered gate adapters; it is not a bypass.
Each adapter remains responsible for its own authentication, isolation,
permission, malware, and readiness checks. The outside-in Internet source gate
is an immutable deny for this controller and is forced closed on every pass.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol
from uuid import uuid4

MAX_TEST_WINDOW = timedelta(minutes=30)
EXTERNAL_SOURCE_GATE = "outside_internet_source"


class GateControllerError(RuntimeError):
    pass


@dataclass(frozen=True)
class GateSpec:
    gate_id: str
    testable: bool = True
    protected_external_source: bool = False
    scope: str = "clone"
    required_controls: tuple[str, ...] = ()


class GateBackend(Protocol):
    """Durable Clone adapter contract; implementations must persist audit/window state."""

    def list_gates(self) -> list[GateSpec]: ...
    def get_gate_state(self, gate_id: str) -> str: ...
    def open_gate(self, gate_id: str, *, actor: str, purpose: str, window_id: str) -> None:
        """Open only after this gate's own controls/preconditions pass."""
        ...
    def close_gate(self, gate_id: str, *, actor: str, reason: str, window_id: str) -> None: ...
    def save_window(self, window: dict) -> None: ...
    def get_active_windows(self) -> list[dict]: ...
    def finish_window(self, window_id: str, *, status: str, finished_at: str) -> None: ...
    def audit(self, event: str, details: dict) -> None: ...


class CloneSupervisorGateController:
    """Owner-authorized, time-bounded orchestration; never opens the Internet gate."""

    def __init__(self, backend: GateBackend, *, owner_id: str = "clone-owner") -> None:
        self.backend = backend
        self.owner_id = owner_id

    @staticmethod
    def _now(value: datetime | None = None) -> datetime:
        current = value or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise GateControllerError("timezone_aware_time_required")
        return current.astimezone(timezone.utc)

    def start_test_window(
        self, *, actor: str, owner_authorized: bool,
        duration_minutes: int = 15, now: datetime | None = None,
    ) -> dict:
        current = self._now(now)
        if not owner_authorized or actor != self.owner_id:
            raise GateControllerError("owner_authorization_required")
        if not 1 <= duration_minutes <= 30:
            raise GateControllerError("test_window_must_be_1_to_30_minutes")
        if self.backend.get_active_windows():
            raise GateControllerError("test_window_already_active")

        specs = self.backend.list_gates()
        ids = [spec.gate_id for spec in specs]
        if len(ids) != len(set(ids)) or not ids:
            raise GateControllerError("gate_registry_invalid")
        if any(spec.scope != "clone" for spec in specs):
            raise GateControllerError("non_clone_gate_in_registry")
        if any(not spec.gate_id or not spec.required_controls for spec in specs):
            raise GateControllerError("every_gate_requires_explicit_control_manifest")
        protected = [s for s in specs if s.protected_external_source or s.gate_id == EXTERNAL_SOURCE_GATE]
        if len(protected) != 1:
            raise GateControllerError("exactly_one_protected_external_source_gate_required")

        window_id = "clone-test-" + uuid4().hex
        previous = {spec.gate_id: self.backend.get_gate_state(spec.gate_id) for spec in specs}
        expires = current + timedelta(minutes=duration_minutes)
        window = {
            "window_id": window_id, "actor": actor, "scope": "clone_only",
            "started_at": current.isoformat(), "expires_at": expires.isoformat(),
            "previous_states": previous, "opened_gates": [], "status": "opening",
            "external_source_gate": EXTERNAL_SOURCE_GATE,
        }
        self.backend.save_window(window)
        self.backend.audit("test_window_requested", {
            "window_id": window_id, "actor": actor, "scope": "clone_only",
            "duration_minutes": duration_minutes,
            "external_source_gate": "forced_closed_and_excluded",
        })

        try:
            # Keep the outside-in gate shut even if it was unexpectedly open.
            self.backend.close_gate(
                EXTERNAL_SOURCE_GATE, actor=actor,
                reason="protected_external_source_gate_never_opened_by_test_override",
                window_id=window_id,
            )
            for spec in specs:
                if spec.gate_id == EXTERNAL_SOURCE_GATE or spec.protected_external_source:
                    continue
                if not spec.testable:
                    continue
                if previous[spec.gate_id] != "open":
                    self.backend.open_gate(
                        spec.gate_id, actor=actor, purpose="guarded_test_window",
                        window_id=window_id,
                    )
                    window["opened_gates"].append(spec.gate_id)
            window["status"] = "active"
            self.backend.save_window(window)
            self.backend.audit("test_window_opened", {
                "window_id": window_id, "opened_gates": list(window["opened_gates"]),
                "excluded_gate": EXTERNAL_SOURCE_GATE, "expires_at": expires.isoformat(),
            })
            return window
        except Exception as exc:
            # Roll back only gates this controller opened; never touch Master.
            failures = []
            if self.backend.get_gate_state(EXTERNAL_SOURCE_GATE) != "closed":
                failures.append("protected_external_source_gate_not_verified_closed")
            for gate_id in reversed(window["opened_gates"]):
                try:
                    self.backend.close_gate(
                        gate_id, actor=actor, reason="test_window_start_rollback",
                        window_id=window_id,
                    )
                except Exception as close_exc:
                    failures.append(type(close_exc).__name__)
            window["status"] = "rollback_incomplete" if failures else "failed_closed"
            window["rollback_errors"] = failures
            self.backend.save_window(window)
            self.backend.audit("test_window_open_failed", {
                "window_id": window_id, "error": type(exc).__name__,
                "rollback_errors": failures,
            })
            raise GateControllerError("test_window_open_failed_closed") from exc

    def end_test_window(
        self, *, actor: str, window_id: str, now: datetime | None = None,
        reason: str = "testing_window_complete",
    ) -> dict:
        current = self._now(now)
        windows = [w for w in self.backend.get_active_windows() if w.get("window_id") == window_id]
        if not windows:
            raise GateControllerError("active_test_window_not_found")
        window = windows[0]
        if actor != self.owner_id and actor != window.get("actor"):
            raise GateControllerError("window_owner_or_requester_required")

        errors = []
        # Close gates opened for testing, then restore their exact pre-window state.
        for gate_id in reversed(window.get("opened_gates", [])):
            try:
                self.backend.close_gate(
                    gate_id, actor=actor, reason=reason, window_id=window_id,
                )
                if window["previous_states"].get(gate_id) == "open":
                    self.backend.open_gate(
                        gate_id, actor=actor, purpose="restore_pre_test_state",
                        window_id=window_id,
                    )
            except Exception as exc:
                errors.append({"gate_id": gate_id, "error": type(exc).__name__})
        try:
            self.backend.close_gate(
                EXTERNAL_SOURCE_GATE, actor=actor,
                reason="protected_external_source_gate_remains_closed",
                window_id=window_id,
            )
        except Exception as exc:
            errors.append({"gate_id": EXTERNAL_SOURCE_GATE, "error": type(exc).__name__})

        status = "restore_failed" if errors else "closed_and_restored"
        self.backend.finish_window(window_id, status=status, finished_at=current.isoformat())
        self.backend.audit("test_window_closed", {
            "window_id": window_id, "status": status, "reason": reason,
            "errors": errors, "external_source_gate": "closed",
        })
        if errors:
            raise GateControllerError("test_window_restore_incomplete")
        return {"window_id": window_id, "status": status, "external_source_gate": "closed"}

    def recover_expired_windows(self, *, now: datetime | None = None) -> list[dict]:
        current = self._now(now)
        recovered = []
        for window in self.backend.get_active_windows():
            expiry = datetime.fromisoformat(window["expires_at"])
            if expiry.tzinfo is None:
                self.backend.audit("test_window_recovery_blocked", {
                    "window_id": window.get("window_id"), "reason": "expiry_timezone_missing",
                })
                continue
            if current >= expiry.astimezone(timezone.utc):
                try:
                    result = self.end_test_window(
                        actor=self.owner_id, window_id=window["window_id"], now=current,
                        reason="automatic_expiry_recovery",
                    )
                    recovered.append(result)
                except GateControllerError:
                    # Leave durable error evidence; never claim regular mode restored.
                    self.backend.audit("test_window_recovery_failed", {
                        "window_id": window.get("window_id"),
                    })
        return recovered
