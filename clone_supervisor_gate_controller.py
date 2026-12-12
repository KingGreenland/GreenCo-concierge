"""Clone-only supervisor for a bounded internal test window.

The Librarian owns its external-source session gate. The supervisor never
opens or closes that gate: an owner operates it through the Librarian actuator.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Protocol
from uuid import uuid4

MAX_TEST_WINDOW = timedelta(minutes=30)
DEFAULT_TEST_WINDOW_MINUTES = 15
REQUIRED_PREFLIGHTS = (
    "clone_owner_identity",
    "clone_service_and_database_isolation",
    "data_and_agent_permission_boundaries",
    "safe_execution_and_quarantine",
    "audit_and_recovery_readiness",
    "backup_restore_verified",
    "recovery_principal_ready",
)


class GateControllerError(RuntimeError):
    pass


class GateBackend(Protocol):
    """Durable adapter; all state changes must be atomic and Clone-scoped."""

    def authorize_owner(self, actor: str) -> bool: ...
    def authorize_recovery(self, actor: str) -> bool: ...
    def reserve_window(self, window: dict) -> bool: ...
    def preflight_test_window(self, actor: str) -> dict[str, bool]: ...
    def snapshot_regular_mode(self) -> dict: ...
    def open_internal_test_window(self, *, actor: str, window_id: str, expires_at: str) -> None: ...
    def close_internal_test_window(self, *, actor: str, window_id: str, reason: str) -> None: ...
    def restore_regular_mode(self, *, snapshot: dict, actor: str, window_id: str) -> None: ...
    def librarian_gate_is_open(self) -> bool:
        """Read-only state from the Librarian's authoritative gate."""
        ...
    def librarian_gate_is_closed(self) -> bool:
        """Read-only state from the Librarian's authoritative gate."""
        ...
    def internal_test_window_is_open(self) -> bool: ...
    def save_window(self, window: dict) -> None: ...
    def get_active_windows(self) -> list[dict]: ...
    def finish_window(self, window_id: str, *, status: str, finished_at: str) -> None: ...
    def audit(self, event: str, details: dict) -> None: ...


class CloneSupervisorGateController:
    """Coordinates one internal test window without controlling Librarian gates."""

    def __init__(self, backend: GateBackend) -> None:
        self.backend = backend

    @staticmethod
    def _now(value: datetime | None = None) -> datetime:
        current = value or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise GateControllerError("timezone_aware_time_required")
        return current.astimezone(timezone.utc)

    def start_test_window(
        self, *, actor: str, duration_minutes: int = DEFAULT_TEST_WINDOW_MINUTES,
        now: datetime | None = None,
    ) -> dict:
        current = self._now(now)
        if not self.backend.authorize_owner(actor):
            raise GateControllerError("owner_authorization_required")
        if (isinstance(duration_minutes, bool) or not isinstance(duration_minutes, int)
                or not 1 <= duration_minutes <= 30):
            raise GateControllerError("test_window_must_be_1_to_30_minutes")
        if self.backend.get_active_windows():
            raise GateControllerError("test_window_already_active")

        # Owner must first open the existing Librarian gate through its actuator.
        # This supervisor only reads its state; it never changes it.
        if not self.backend.librarian_gate_is_open():
            self.backend.audit("test_window_denied", {
                "reason": "librarian_gate_not_confirmed_open", "actor": actor,
            })
            raise GateControllerError("librarian_gate_must_be_open_before_testing")

        window_id = "clone-test-" + uuid4().hex
        expires = current + timedelta(minutes=duration_minutes)
        checks = self.backend.preflight_test_window(actor)
        failed = [name for name in REQUIRED_PREFLIGHTS if checks.get(name) is not True]
        if failed:
            self.backend.audit("test_window_denied", {
                "window_id": window_id, "failed_preflights": failed,
            })
            raise GateControllerError("test_window_preflight_failed")

        snapshot = self.backend.snapshot_regular_mode()
        window = {
            "window_id": window_id, "actor": actor, "scope": "clone_only",
            "started_at": current.isoformat(), "expires_at": expires.isoformat(),
            "regular_mode_snapshot": snapshot, "status": "opening",
            "librarian_gate": "owner_opened_and_verified",
        }
        if not self.backend.reserve_window(window):
            raise GateControllerError("test_window_already_active")
        try:
            # A durable reservation must not be left active if the required
            # audit write fails before any actuator is called.
            try:
                self.backend.audit("test_window_requested", {
                    "window_id": window_id, "actor": actor, "scope": "clone_only",
                    "duration_minutes": duration_minutes, "preflights": checks,
                    "librarian_gate": "open",
                })
            except Exception as exc:
                self.backend.finish_window(
                    window_id, status="failed_closed", finished_at=current.isoformat(),
                )
                raise GateControllerError("test_window_audit_unavailable") from exc
            self.backend.open_internal_test_window(
                actor=actor, window_id=window_id, expires_at=expires.isoformat(),
            )
            if not self.backend.internal_test_window_is_open():
                raise GateControllerError("internal_test_window_open_not_verified")
            if not self.backend.librarian_gate_is_open():
                raise GateControllerError("librarian_gate_state_changed_during_open")
            window["status"] = "active"
            self.backend.save_window(window)
            self.backend.audit("test_window_opened", {
                "window_id": window_id, "expires_at": expires.isoformat(),
                "librarian_gate": "open",
            })
            return window
        except Exception as exc:
            errors = []
            try:
                self.backend.close_internal_test_window(
                    actor=actor, window_id=window_id, reason="start_rollback",
                )
            except Exception as close_exc:
                errors.append("internal_close:" + type(close_exc).__name__)
            # Do not restore normal mode while the owner-operated Librarian gate
            # is still open. The owner must close it through Librarian first.
            try:
                if not self.backend.librarian_gate_is_closed():
                    errors.append("librarian_gate_requires_owner_close")
                elif not errors:
                    self.backend.restore_regular_mode(
                        snapshot=snapshot, actor=actor, window_id=window_id,
                    )
            except Exception as restore_exc:
                errors.append("restore:" + type(restore_exc).__name__)
            window["status"] = "rollback_incomplete" if errors else "failed_closed"
            window["rollback_errors"] = errors
            self.backend.save_window(window)
            self.backend.audit("test_window_open_failed", {
                "window_id": window_id, "error": type(exc).__name__,
                "rollback_errors": errors,
            })
            raise GateControllerError("test_window_open_failed_closed") from exc

    def end_test_window(
        self, *, actor: str, window_id: str, now: datetime | None = None,
        reason: str = "testing_window_complete",
    ) -> dict:
        current = self._now(now)
        matches = [w for w in self.backend.get_active_windows()
                   if w.get("window_id") == window_id]
        if not matches:
            raise GateControllerError("active_test_window_not_found")
        window = matches[0]
        owner_authorized = self.backend.authorize_owner(actor)
        recovery_authorized = self.backend.authorize_recovery(actor)
        if not (owner_authorized or recovery_authorized):
            raise GateControllerError("owner_or_recovery_authorization_required")
        # The dedicated recovery identity is for expiry recovery only. It must
        # never be able to terminate an owner's still-valid test window early.
        if recovery_authorized and not owner_authorized:
            try:
                expiry = datetime.fromisoformat(window["expires_at"])
                if expiry.tzinfo is None:
                    raise ValueError("timezone_missing")
            except (KeyError, TypeError, ValueError) as exc:
                raise GateControllerError("recovery_expiry_timestamp_invalid") from exc
            if current < expiry.astimezone(timezone.utc):
                raise GateControllerError("recovery_not_permitted_before_expiry")

        # Ordering is intentional: owner closes the Librarian gate first. Only
        # after read-back confirms CLOSED may the supervisor restore regular mode.
        if not self.backend.librarian_gate_is_closed():
            self.backend.audit("test_window_close_blocked", {
                "window_id": window_id, "reason": "librarian_gate_not_closed",
                "actor": actor,
            })
            raise GateControllerError("librarian_gate_must_be_closed_by_owner_first")

        errors = []
        try:
            self.backend.close_internal_test_window(
                actor=actor, window_id=window_id, reason=reason,
            )
        except Exception as exc:
            errors.append({"step": "close_internal_window", "error": type(exc).__name__})
        if self.backend.internal_test_window_is_open():
            errors.append({"step": "internal_window", "error": "still_open"})
        if not errors:
            try:
                self.backend.restore_regular_mode(
                    snapshot=window["regular_mode_snapshot"], actor=actor, window_id=window_id,
                )
            except Exception as exc:
                errors.append({"step": "restore_regular_mode", "error": type(exc).__name__})

        status = "restore_failed" if errors else "closed_and_restored"
        self.backend.finish_window(window_id, status=status, finished_at=current.isoformat())
        self.backend.audit("test_window_closed", {
            "window_id": window_id, "status": status, "reason": reason,
            "errors": errors, "librarian_gate": "closed",
        })
        if errors:
            raise GateControllerError("test_window_restore_incomplete")
        return {"window_id": window_id, "status": status, "librarian_gate": "closed"}

    def recover_expired_windows(self, *, now: datetime | None = None) -> list[dict]:
        current = self._now(now)
        recovered = []
        for window in self.backend.get_active_windows():
            try:
                expiry = datetime.fromisoformat(window["expires_at"])
                if expiry.tzinfo is None:
                    raise ValueError("timezone_missing")
            except (KeyError, TypeError, ValueError):
                self.backend.audit("test_window_recovery_blocked", {
                    "window_id": window.get("window_id"), "reason": "invalid_expiry_timestamp",
                })
                continue
            if current >= expiry.astimezone(timezone.utc):
                try:
                    recovered.append(self.end_test_window(
                        actor="clone-supervisor-recovery", window_id=window["window_id"],
                        now=current, reason="automatic_expiry_recovery",
                    ))
                except GateControllerError:
                    self.backend.audit("test_window_recovery_failed", {
                        "window_id": window.get("window_id"),
                    })
        return recovered
