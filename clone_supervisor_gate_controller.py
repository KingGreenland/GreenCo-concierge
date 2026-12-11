"""Clone-only supervisor for one guarded internal test window.

Subsystem security requirements are preflight controls, not independent admin
bypass gates. The outside-in Internet source remains a separate hard-deny.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Protocol
from uuid import uuid4

MAX_TEST_WINDOW = timedelta(minutes=30)
DEFAULT_TEST_WINDOW_MINUTES = 15
EXTERNAL_SOURCE_GATE = "outside_internet_source"
REQUIRED_PREFLIGHTS = (
    "clone_owner_identity",
    "clone_service_and_database_isolation",
    "data_and_agent_permission_boundaries",
    "safe_execution_and_quarantine",
    "audit_and_recovery_readiness",
)


class GateControllerError(RuntimeError):
    pass


class GateBackend(Protocol):
    """Durable adapter. It must implement atomic Clone-only state changes."""

    def authorize_owner(self, actor: str) -> bool: ...
    def authorize_recovery(self, actor: str) -> bool:
        """Authorize only the narrowly scoped Clone recovery service identity."""
        ...
    def reserve_window(self, window: dict) -> bool:
        """Atomically reserve a window only when no other active window exists."""
        ...
    def preflight_test_window(self, actor: str) -> dict[str, bool]:
        """Return verified results for every REQUIRED_PREFLIGHTS entry."""
        ...
    def snapshot_regular_mode(self) -> dict: ...
    def open_internal_test_window(self, *, actor: str, window_id: str, expires_at: str) -> None: ...
    def close_internal_test_window(self, *, actor: str, window_id: str, reason: str) -> None: ...
    def restore_regular_mode(self, *, snapshot: dict, actor: str, window_id: str) -> None:
        """Restore Clone regular-mode state; MUST NOT open external source access."""
        ...
    def force_close_external_source(self, *, actor: str, window_id: str, reason: str) -> None: ...
    def external_source_is_closed(self) -> bool: ...
    def internal_test_window_is_open(self) -> bool: ...
    def save_window(self, window: dict) -> None: ...
    def get_active_windows(self) -> list[dict]: ...
    def finish_window(self, window_id: str, *, status: str, finished_at: str) -> None: ...
    def audit(self, event: str, details: dict) -> None: ...


class CloneSupervisorGateController:
    """One owner-controlled internal test window; no Internet-gate override."""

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
        if not 1 <= duration_minutes <= 30:
            raise GateControllerError("test_window_must_be_1_to_30_minutes")
        if self.backend.get_active_windows():
            raise GateControllerError("test_window_already_active")

        window_id = "clone-test-" + uuid4().hex
        expires = current + timedelta(minutes=duration_minutes)

        # Never let a test-window request enable outside-in source access.
        self.backend.force_close_external_source(
            actor=actor, window_id=window_id, reason="supervisor_hard_deny",
        )
        if not self.backend.external_source_is_closed():
            self.backend.audit("test_window_denied", {
                "window_id": window_id, "reason": "external_source_gate_not_confirmed_closed",
            })
            raise GateControllerError("external_source_gate_must_be_closed")

        checks = self.backend.preflight_test_window(actor)
        failed = [name for name in REQUIRED_PREFLIGHTS if checks.get(name) is not True]
        if failed:
            self.backend.audit("test_window_denied", {
                "window_id": window_id, "failed_preflights": failed,
            })
            raise GateControllerError("test_window_preflight_failed")

        snapshot = self.backend.snapshot_regular_mode()
        window = {
            "window_id": window_id,
            "actor": actor,
            "scope": "clone_only",
            "started_at": current.isoformat(),
            "expires_at": expires.isoformat(),
            "regular_mode_snapshot": snapshot,
            "status": "opening",
            "external_source_gate": "forced_closed",
        }
        if not self.backend.reserve_window(window):
            raise GateControllerError("test_window_already_active")
        self.backend.audit("test_window_requested", {
            "window_id": window_id, "actor": actor, "scope": "clone_only",
            "duration_minutes": duration_minutes,
            "external_source_gate": "closed_and_excluded",
            "preflights": checks,
        })

        try:
            self.backend.open_internal_test_window(
                actor=actor, window_id=window_id, expires_at=expires.isoformat(),
            )
            if not self.backend.internal_test_window_is_open():
                raise GateControllerError("internal_test_window_open_not_verified")
            if not self.backend.external_source_is_closed():
                raise GateControllerError("external_source_gate_opened_unexpectedly")
            window["status"] = "active"
            self.backend.save_window(window)
            self.backend.audit("test_window_opened", {
                "window_id": window_id, "expires_at": expires.isoformat(),
                "external_source_gate": "closed",
            })
            return window
        except Exception as exc:
            errors = []
            try:
                self.backend.close_internal_test_window(
                    actor=actor, window_id=window_id, reason="start_rollback",
                )
            except Exception as close_exc:
                errors.append(type(close_exc).__name__)
            try:
                self.backend.restore_regular_mode(
                    snapshot=snapshot, actor=actor, window_id=window_id,
                )
            except Exception as restore_exc:
                errors.append(type(restore_exc).__name__)
            try:
                self.backend.force_close_external_source(
                    actor=actor, window_id=window_id, reason="start_rollback_hard_deny",
                )
                if not self.backend.external_source_is_closed():
                    errors.append("external_source_close_unverified")
            except Exception as external_exc:
                errors.append(type(external_exc).__name__)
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
        matches = [
            w for w in self.backend.get_active_windows()
            if w.get("window_id") == window_id
        ]
        if not matches:
            raise GateControllerError("active_test_window_not_found")
        window = matches[0]
        if not (self.backend.authorize_owner(actor) or self.backend.authorize_recovery(actor)):
            raise GateControllerError("owner_or_recovery_authorization_required")

        errors = []
        try:
            self.backend.close_internal_test_window(
                actor=actor, window_id=window_id, reason=reason,
            )
        except Exception as exc:
            errors.append({"step": "close_internal_window", "error": type(exc).__name__})
        try:
            self.backend.restore_regular_mode(
                snapshot=window["regular_mode_snapshot"], actor=actor, window_id=window_id,
            )
        except Exception as exc:
            errors.append({"step": "restore_regular_mode", "error": type(exc).__name__})
        try:
            self.backend.force_close_external_source(
                actor=actor, window_id=window_id, reason="external_source_hard_deny",
            )
            if not self.backend.external_source_is_closed():
                errors.append({"step": "external_source", "error": "close_unverified"})
        except Exception as exc:
            errors.append({"step": "external_source", "error": type(exc).__name__})

        if self.backend.internal_test_window_is_open():
            errors.append({"step": "internal_window", "error": "still_open"})
        status = "restore_failed" if errors else "closed_and_restored"
        self.backend.finish_window(window_id, status=status, finished_at=current.isoformat())
        self.backend.audit("test_window_closed", {
            "window_id": window_id, "status": status, "reason": reason,
            "errors": errors, "external_source_gate": "closed",
        })
        if errors:
            raise GateControllerError("test_window_restore_incomplete")
        return {
            "window_id": window_id, "status": status,
            "external_source_gate": "closed",
        }

    def recover_expired_windows(self, *, now: datetime | None = None) -> list[dict]:
        current = self._now(now)
        recovered = []
        for window in self.backend.get_active_windows():
            try:
                expiry = datetime.fromisoformat(window["expires_at"])
                if expiry.tzinfo is None:
                    raise ValueError("timezone_missing")
            except (KeyError, ValueError):
                self.backend.audit("test_window_recovery_blocked", {
                    "window_id": window.get("window_id"),
                    "reason": "invalid_expiry_timestamp",
                })
                continue
            if current >= expiry.astimezone(timezone.utc):
                try:
                    recovered.append(self.end_test_window(
                        actor=window["actor"], window_id=window["window_id"],
                        now=current, reason="automatic_expiry_recovery",
                    ))
                except GateControllerError:
                    self.backend.audit("test_window_recovery_failed", {
                        "window_id": window.get("window_id"),
                    })
        return recovered
