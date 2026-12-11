"""Runtime adapter for the Clone-only supervisor controller.

All durable writes use the isolated Clone database module. The Librarian gate
is observed read-only and remains operated only by its own owner actuator.
"""
from __future__ import annotations

from datetime import datetime, timezone
import os
import threading
import time

import owner_auth
import database
import clone_supervisor_store as store
from clone_supervisor_gate_controller import CloneSupervisorGateController, GateControllerError


class PostgresCloneGateBackend:
    def authorize_owner(self, actor: str) -> bool:
        return isinstance(actor, str) and actor.strip().lower() in owner_auth.allowed_emails()

    def authorize_recovery(self, actor: str) -> bool:
        # This identity is used only by the private runtime recovery worker;
        # no HTTP route accepts or forwards an actor value.
        secret = os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "")
        return actor == "clone-supervisor-recovery" and len(secret) >= 32

    def reserve_window(self, window: dict) -> bool:
        return store.reserve_window(window)

    def preflight_test_window(self, actor: str) -> dict[str, bool]:
        checks = {
            "clone_owner_identity": self.authorize_owner(actor),
            "clone_service_and_database_isolation": False,
            "data_and_agent_permission_boundaries": False,
            "safe_execution_and_quarantine": False,
            "audit_and_recovery_readiness": False,
            "backup_restore_verified": False,
            "recovery_principal_ready": (
                len(os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "")) >= 32
                and _RECOVERY_WORKER_STARTED
            ),
        }
        try:
            import librarian_connection_checker
            import connection_checker_store
            import greenco_knowledge_matrix
            librarian_connection_checker.verify_clone_database_isolation()
            connection_checker_store.verify_schema()
            greenco_knowledge_matrix.verify_schema()
            checks["clone_service_and_database_isolation"] = True
        except Exception:
            pass

        try:
            import access_boundary
            import greenco_clone_control
            capability = access_boundary.capability_report()
            checks["data_and_agent_permission_boundaries"] = (
                capability.get("default") == "deny"
                and capability.get("member_scoped") is True
                and capability.get("resource_and_action_bound") is True
                and capability.get("external_connectors_enforced") is True
                and greenco_clone_control.coordination_route_allowed(
                    "POST", "/api/admin/coordination/work-orders"
                ) is True
                and greenco_clone_control.coordination_route_allowed(
                    "POST", "/api/coordination/remote/execute"
                ) is False
            )
        except Exception:
            pass

        try:
            import connection_checker_fetch
            import sandbox_runner
            scanner = connection_checker_fetch.malware_scanner_readiness()
            sandbox = sandbox_runner.status()
            checks["safe_execution_and_quarantine"] = (
                scanner.get("ready") is True
                and sandbox.get("network_policy") == "deny-all"
                and database.protected_diagnostics_enabled() is True
            )
        except Exception:
            pass

        try:
            import greenco_operational_log
            import internal_recovery_controller
            log_status = greenco_operational_log.operational_log_status()
            recovery = internal_recovery_controller.recovery_manifest()
            recovery_store = recovery.get("operational_log_store", {})
            checks["audit_and_recovery_readiness"] = (
                bool(log_status.get("sink"))
                and store.verify_schema().get("ready") is True
            )
            checks["backup_restore_verified"] = recovery_store.get("backup_restore_verified") is True
        except Exception:
            pass
        return checks

    def snapshot_regular_mode(self) -> dict:
        # This snapshot contains only safe configuration booleans; no secrets.
        return {
            "mode": "normal",
            "clone_service_id": database.CLONE_SERVICE_ID,
            "internal_test_owner_approved": database.protected_diagnostics_enabled(),
            "matrix_isolated": __import__("os").environ.get(
                "GREENCO_CLONE_MATRIX_ISOLATED", ""
            ).strip().lower() == "true",
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }

    def open_internal_test_window(self, *, actor: str, window_id: str, expires_at: str) -> None:
        store.mark_internal_open(window_id, actor)

    def close_internal_test_window(self, *, actor: str, window_id: str, reason: str) -> None:
        store.mark_internal_closed(window_id, actor, reason)

    def restore_regular_mode(self, *, snapshot: dict, actor: str, window_id: str) -> None:
        if store.internal_window_is_open():
            raise GateControllerError("internal_test_window_still_open")
        if snapshot.get("mode") != "normal" or snapshot.get("clone_service_id") != database.CLONE_SERVICE_ID:
            raise GateControllerError("regular_mode_snapshot_invalid")
        store.audit("regular_mode_restored", {
            "snapshot_mode": snapshot.get("mode"),
            "captured_at": snapshot.get("captured_at"),
        }, actor=actor, window_id=window_id)

    def librarian_gate_is_open(self) -> bool:
        import librarian_connection_checker
        import connection_checker_store
        librarian_connection_checker.verify_clone_database_isolation()
        connection_checker_store.verify_schema()
        return any(row.get("status") == "active" for row in connection_checker_store.recent())

    def librarian_gate_is_closed(self) -> bool:
        return not self.librarian_gate_is_open()

    def internal_test_window_is_open(self) -> bool:
        return store.internal_window_is_open()

    def save_window(self, window: dict) -> None:
        store.save_window(window)

    def get_active_windows(self) -> list[dict]:
        return store.get_active_windows()

    def finish_window(self, window_id: str, *, status: str, finished_at: str) -> None:
        window = store.get_window(window_id)
        if not window:
            raise GateControllerError("supervisor_window_not_found")
        store.finish_window(
            window_id, status=status, finished_at=finished_at,
            actor=window.get("actor", "clone-supervisor"),
            reason=window.get("finish_reason") or "",
        )

    def audit(self, event: str, details: dict) -> None:
        actor = details.get("actor") if isinstance(details, dict) else None
        window_id = details.get("window_id", "control-plane") if isinstance(details, dict) else "control-plane"
        store.audit(event, details or {}, actor=actor or "clone-supervisor", window_id=window_id)


def status() -> dict:
    try:
        schema = store.verify_schema()
        windows = store.get_active_windows()
        active = [item for item in windows if item.get("status") in store.ACTIVE_STATUSES]
        recovery_configured = len(os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "")) >= 32
        recovery_ready = recovery_configured and _RECOVERY_WORKER_STARTED
        unresolved = [
            item for item in active
            if item.get("status") in {"closing", "rollback_incomplete", "restore_failed"}
        ]
        blockers = []
        if not recovery_configured:
            blockers.append("dedicated_recovery_principal_not_configured")
        if not _RECOVERY_WORKER_STARTED:
            blockers.append("expiry_recovery_worker_not_started")
        if unresolved:
            blockers.append("supervisor_window_close_or_restore_unresolved")
        return {
            "state": "open" if any(item.get("internal_open") for item in active) else "closed",
            "ready": bool(schema.get("ready")) and recovery_ready and not unresolved,
            "schema": schema,
            "active_window_count": len(windows),
            "active_windows": windows,
            "recovery_principal_configured": recovery_configured,
            "recovery_worker_started": _RECOVERY_WORKER_STARTED,
            "blockers": blockers,
        }
    except Exception as exc:
        return {
            "state": "not_operational",
            "ready": False,
            "schema": {"ready": False},
            "active_window_count": None,
            "active_windows": [],
            "recovery_principal_configured": len(os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "")) >= 32,
            "recovery_worker_started": _RECOVERY_WORKER_STARTED,
            "blockers": [type(exc).__name__] + ([] if (
                len(os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "")) >= 32 and _RECOVERY_WORKER_STARTED
            ) else ["separate_recovery_principal_or_worker_not_ready"]),
        }


def actuate(*, action: str, actor: str, window_id: str | None = None,
            duration_minutes: int = 15, reason: str = "testing_window_complete") -> dict:
    store.verify_schema()
    controller = CloneSupervisorGateController(PostgresCloneGateBackend())
    if action == "start":
        return controller.start_test_window(actor=actor, duration_minutes=duration_minutes)
    if action == "end":
        if not isinstance(window_id, str) or not window_id.strip():
            raise GateControllerError("test_window_id_required")
        return controller.end_test_window(actor=actor, window_id=window_id, reason=reason)
    raise GateControllerError("unsupported_supervisor_action")


_RECOVERY_WORKER_LOCK = threading.Lock()
_RECOVERY_WORKER_STARTED = False


def _recovery_worker_loop() -> None:
    while True:
        try:
            if os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "") and database.database_writes_enabled():
                controller = CloneSupervisorGateController(PostgresCloneGateBackend())
                controller.recover_expired_windows()
        except Exception as exc:
            # Never log tokens, connection strings, or exception messages.
            print("Clone supervisor expiry recovery deferred: " + type(exc).__name__, flush=True)
        time.sleep(30)


def start_recovery_worker() -> bool:
    """Start private expiry recovery only when a dedicated service secret exists."""
    global _RECOVERY_WORKER_STARTED
    if len(os.environ.get("GREENCO_CLONE_RECOVERY_TOKEN", "")) < 32:
        return False
    with _RECOVERY_WORKER_LOCK:
        if _RECOVERY_WORKER_STARTED:
            return True
        thread = threading.Thread(
            target=_recovery_worker_loop,
            name="greenco-clone-supervisor-recovery",
            daemon=True,
        )
        thread.start()
        _RECOVERY_WORKER_STARTED = True
    return True
