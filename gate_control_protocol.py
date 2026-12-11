"""Clone-only gate control protocol and safe simulation adapter.

This module records authorized control intent and simulated feedback only. It has
no PLC, relay, GPIO, network, or physical actuator driver. A hardware adapter must
be separately designed, certified, authorized, and independently commissioned.
"""
from __future__ import annotations

import threading
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any

# The Concierge Station control plane owns the canonical physical gate IDs.
from clone_gate_control_plane import (
    PHYSICAL_BASELINE_GATE_IDS as BASELINE_GATE_IDS,
    OUTSIDE_ACCESS_GATE_ID,
)
CLONE_ID = "greenco-concierge-evolution-test"
MAX_TEST_WINDOW_SECONDS = 2 * 60 * 60


class GateControlError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


class GateControlProtocol:
    """Fail-closed, auditable, in-memory gate-control state machine for simulation."""

    def __init__(self, state_store=None) -> None:
        self._lock = threading.RLock()
        self._state_store = state_store
        self._state_store_ready = False
        self._gates: dict[str, dict[str, Any]] = {
            gate_id: {
                "gate_id": gate_id, "kind": "internal_program_gate",
                "observed_state": "UNKNOWN", "desired_state": None,
                "program_id": None, "affected_functions": [], "switch_id": None, "actuator_id": None,
                "commissioning_status": "UNCOMMISSIONED", "override_active": False,
                "interlocks_verified": False, "last_feedback_at": None,
                "pending_command_id": None,
            }
            for gate_id in BASELINE_GATE_IDS
        }
        self._gates[OUTSIDE_ACCESS_GATE_ID] = {
            "gate_id": OUTSIDE_ACCESS_GATE_ID, "kind": "outside_access_boundary",
            "observed_state": "UNKNOWN", "desired_state": "CLOSED",
            "program_id": None, "affected_functions": [], "switch_id": None, "actuator_id": None,
            "commissioning_status": "UNCOMMISSIONED", "override_active": False,
            "interlocks_verified": False, "last_feedback_at": None,
            "control_status": "DEFAULT_CLOSED_UNVERIFIED",
            "pending_command_id": None,
        }
        self._test_window: dict[str, Any] | None = None
        self._events: list[dict[str, Any]] = []
        self._audit_attempt_count = 0
        self._audit_durable_count = 0
        self._audit_last_result: dict[str, Any] = {"recorded": False, "durable": False}
        if self._state_store is not None:
            try:
                restored = self._state_store.load_gate_states()
                if not isinstance(restored, dict):
                    raise ValueError("persisted_gate_state_invalid")
                for gate_id, persisted in restored.items():
                    if gate_id not in self._gates or not isinstance(persisted, dict):
                        raise ValueError("persisted_gate_state_unknown")
                    gate = self._gates[gate_id]
                    allowed_fields = {
                        "gate_id", "kind", "observed_state", "desired_state",
                        "program_id", "affected_functions", "switch_id", "actuator_id", "commissioning_status",
                        "override_active", "interlocks_verified", "last_feedback_at",
                        "pending_command_id", "control_status", "last_override_actor",
                        "last_override_reason", "last_override_function",
                    }
                    if set(persisted) - allowed_fields:
                        raise ValueError("persisted_gate_state_fields_invalid")
                    if persisted.get("gate_id") != gate_id:
                        raise ValueError("persisted_gate_identity_mismatch")
                    if persisted.get("observed_state") not in {"UNKNOWN", "OPEN", "CLOSED"}:
                        raise ValueError("persisted_gate_observed_state_invalid")
                    if persisted.get("desired_state") not in {None, "OPEN", "CLOSED"}:
                        raise ValueError("persisted_gate_desired_state_invalid")
                    if not isinstance(persisted.get("override_active"), bool) or not isinstance(persisted.get("interlocks_verified"), bool):
                        raise ValueError("persisted_gate_safety_flags_invalid")
                    if persisted.get("program_id") is not None and not isinstance(persisted.get("program_id"), str):
                        raise ValueError("persisted_gate_program_identity_invalid")
                    if persisted.get("pending_command_id") is not None and not isinstance(persisted.get("pending_command_id"), str):
                        raise ValueError("persisted_gate_pending_command_invalid")
                    functions = persisted.get("affected_functions", [])
                    if (not isinstance(functions, list) or len(functions) > 64
                            or any(not isinstance(value, str) or not value.strip() or len(value) > 120
                                   for value in functions)):
                        raise ValueError("persisted_gate_function_mapping_invalid")
                    gate.update(deepcopy(persisted))
                    # A process restart invalidates old feedback and outstanding
                    # commands. Reconciliation must occur before any program resumes.
                    gate.update({
                        "observed_state": "UNKNOWN",
                        "interlocks_verified": False,
                        "pending_command_id": None,
                        "override_active": True,
                        "control_status": "HOLD_RESTART_RECONCILIATION_REQUIRED",
                    })
                self._state_store_ready = True
                for gate_id in restored:
                    self._append_event("system", "gate_state_recovered_to_unknown", {
                        "gate_id": gate_id,
                        "reason": "process_restart_invalidates_prior_feedback",
                        "physical_actuation_performed": False,
                    }, gate_id=gate_id)
            except Exception as exc:
                raise GateControlError("durable_gate_state_restore_failed_closed") from exc

        self._append_event("system", "controller_initialized", {
            "clone_id": CLONE_ID, "outside_gate_default": "CLOSED",
            "physical_actuation_enabled": False,
        })

    def _append_event(self, actor: str, event: str, details: dict[str, Any],
                      *, gate_id: str | None = None) -> None:
        event_id = str(uuid.uuid4())
        occurred_at = _iso()
        entry = {
            "event_id": event_id, "timestamp": occurred_at,
            "actor": str(actor)[:120], "event": event,
            "details": deepcopy(details),
        }
        self._audit_attempt_count += 1
        if self._state_store is not None:
            try:
                gate_state = deepcopy(self._gates[gate_id]) if gate_id is not None else None
                self._state_store.persist_event(entry, gate_state=gate_state)
            except Exception as exc:
                self._audit_last_result = {
                    "recorded": False, "durable": False,
                    "error_code": type(exc).__name__,
                }
                raise GateControlError("durable_gate_state_write_failed") from exc
        try:
            import greenco_operational_log
            audit = greenco_operational_log.record_event(
                "clone.gate_control", "gate." + event,
                severity="warning" if any(token in event for token in ("failed", "expired", "hold", "rejected")) else "info",
                actor_id=str(actor)[:120], correlation_id=event_id,
                metadata={**details, "gate_event_id": event_id, "occurred_at": occurred_at},
            )
            self._audit_last_result = {
                "recorded": bool(audit.get("recorded")),
                "durable": bool(audit.get("durable")),
                "event_id": audit.get("event_id"),
                "error_code": audit.get("error_code"),
            }
            if self._audit_last_result["durable"]:
                self._audit_durable_count += 1
        except Exception as exc:
            self._audit_last_result = {
                "recorded": False, "durable": False,
                "error_code": type(exc).__name__,
            }
        entry["audit"] = deepcopy(self._audit_last_result)
        self._events.append(entry)
        self._events = self._events[-2000:]

    def _append_gate_event(self, gate_id: str, prior_gate: dict[str, Any],
                           actor: str, event: str, details: dict[str, Any]) -> None:
        try:
            self._append_event(actor, event, details, gate_id=gate_id)
        except Exception:
            self._gates[gate_id] = prior_gate
            raise

    def _require_gate(self, gate_id: str) -> dict[str, Any]:
        if not isinstance(gate_id, str) or gate_id not in self._gates:
            raise GateControlError("unknown_gate_id")
        return self._gates[gate_id]

    def _window_active(self) -> bool:
        if not self._test_window:
            return False
        expires = datetime.fromisoformat(self._test_window["expires_at"])
        if _now() < expires and self._test_window.get("status") == "ACTIVE":
            return True
        if self._test_window.get("status") == "ACTIVE":
            prior_window = deepcopy(self._test_window)
            self._test_window["status"] = "EXPIRED"
            self._test_window["expired_at"] = _iso()
            outside = self._gates[OUTSIDE_ACCESS_GATE_ID]
            needs_close = (
                outside["observed_state"] != "CLOSED"
                or outside.get("pending_command_id") is not None
                or outside.get("desired_state") != "CLOSED"
            )
            prior_gate = deepcopy(outside)
            outside["desired_state"] = "CLOSED"
            close_command_id = None
            if needs_close:
                close_command_id = str(uuid.uuid4())
                outside["pending_command_id"] = close_command_id
                outside["control_status"] = "CLOSE_REQUIRED_FEEDBACK_UNVERIFIED"
            try:
                self._append_event("system", "final_test_window_expired_close_requested", {
                    "window_id": self._test_window["window_id"],
                    "outside_gate_observed_state": outside["observed_state"],
                    "close_command_id": close_command_id,
                    "close_feedback_required": needs_close,
                    "physical_close_performed": False,
                }, gate_id=OUTSIDE_ACCESS_GATE_ID)
            except Exception:
                self._gates[OUTSIDE_ACCESS_GATE_ID] = prior_gate
                self._test_window = prior_window
                raise
        return False

    def open_final_test_window(self, *, actor: str, authorized: bool,
                               reason: str, duration_seconds: int = 1800) -> dict:
        if not authorized:
            raise GateControlError("owner_authorization_required")
        if not isinstance(reason, str) or len(reason.strip()) < 8 or len(reason) > 500:
            raise GateControlError("specific_test_window_reason_required")
        if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, int):
            raise GateControlError("duration_must_be_integer")
        if not 60 <= duration_seconds <= MAX_TEST_WINDOW_SECONDS:
            raise GateControlError("duration_out_of_range")
        with self._lock:
            if self._window_active():
                raise GateControlError("test_window_already_active")
            outside = self._gates[OUTSIDE_ACCESS_GATE_ID]
            if (
                outside.get("observed_state") != "CLOSED"
                or outside.get("desired_state") != "CLOSED"
                or outside.get("pending_command_id") is not None
                or not outside.get("interlocks_verified")
            ):
                raise GateControlError("outside_gate_closed_state_and_interlocks_must_be_verified_before_test_window")
            now = _now()
            self._test_window = {
                "window_id": str(uuid.uuid4()), "purpose": "final_full_system_exploration",
                "status": "ACTIVE", "opened_by": str(actor)[:120],
                "reason": reason.strip(), "opened_at": _iso(now),
                "expires_at": _iso(now + timedelta(seconds=duration_seconds)),
                "duration_seconds": duration_seconds,
            }
            try:
                self._append_event(actor, "final_test_window_opened", self._test_window)
            except Exception:
                self._test_window = None
                raise
            return deepcopy(self._test_window)

    def close_final_test_window(self, *, actor: str, authorized: bool,
                                reason: str = "test window closed") -> dict:
        if not authorized:
            raise GateControlError("owner_authorization_required")
        with self._lock:
            if not self._test_window:
                raise GateControlError("no_test_window")
            outside = self._gates[OUTSIDE_ACCESS_GATE_ID]
            prior_window = deepcopy(self._test_window)
            prior_gate = deepcopy(outside)
            self._test_window["status"] = "CLOSED"
            self._test_window["closed_at"] = _iso()
            self._test_window["closed_by"] = str(actor)[:120]
            self._test_window["close_reason"] = str(reason)[:300]
            needs_close_confirmation = (
                outside["observed_state"] != "CLOSED"
                or outside.get("pending_command_id") is not None
                or outside.get("desired_state") != "CLOSED"
            )
            pending_close_already_exists = (
                bool(outside.get("pending_command_id"))
                and outside.get("desired_state") == "CLOSED"
            )
            outside["desired_state"] = "CLOSED"
            close_command_id = None
            if needs_close_confirmation:
                if pending_close_already_exists:
                    close_command_id = outside["pending_command_id"]
                else:
                    close_command_id = str(uuid.uuid4())
                    outside["pending_command_id"] = close_command_id
                outside["control_status"] = "CLOSE_REQUIRED_FEEDBACK_UNVERIFIED"
            try:
                self._append_event(actor, "final_test_window_closed", {
                    "window_id": self._test_window["window_id"],
                    "outside_gate_observed_state": outside["observed_state"],
                    "close_command_id": close_command_id,
                    "close_feedback_required": needs_close_confirmation,
                    "physical_close_performed": False,
                }, gate_id=OUTSIDE_ACCESS_GATE_ID)
            except Exception:
                self._gates[OUTSIDE_ACCESS_GATE_ID] = prior_gate
                self._test_window = prior_window
                raise
            return {"window": deepcopy(self._test_window),
                    "outside_gate": deepcopy(outside),
                    "physical_close_performed": False}

    def request_override(self, *, gate_id: str, action: str, actor: str,
                         authorized: bool, reason: str,
                         function_id: str = "access") -> dict:
        if not authorized:
            raise GateControlError("owner_authorization_required")
        if not isinstance(action, str) or action not in {"OPEN", "CLOSED", "CLOSE"}:
            raise GateControlError("action_must_be_OPEN_or_CLOSED")
        target_state = "OPEN" if action == "OPEN" else "CLOSED"
        if not isinstance(reason, str) or len(reason.strip()) < 4 or len(reason) > 500:
            raise GateControlError("specific_reason_required")
        if not isinstance(function_id, str) or not function_id.strip() or len(function_id) > 120:
            raise GateControlError("function_id_required")
        with self._lock:
            gate = self._require_gate(gate_id)
            if target_state == "OPEN" and gate_id == OUTSIDE_ACCESS_GATE_ID:
                if function_id not in {"access", "final_full_system_exploration"}:
                    raise GateControlError("outside_gate_open_requires_authorized_access_or_active_final_test_window")
                if function_id == "final_full_system_exploration" and not self._window_active():
                    raise GateControlError("outside_gate_open_requires_authorized_access_or_active_final_test_window")
            if target_state == "OPEN" and gate["observed_state"] == "UNKNOWN":
                raise GateControlError("unknown_observed_state_fails_closed")
            if target_state == "OPEN" and not gate.get("interlocks_verified"):
                raise GateControlError("interlocks_must_be_verified_before_open_request")
            if target_state == "OPEN" and gate_id != OUTSIDE_ACCESS_GATE_ID:
                mapped_functions = set(gate.get("affected_functions") or [])
                if function_id not in mapped_functions:
                    raise GateControlError("override_function_not_mapped_to_gate")
            if gate.get("pending_command_id"):
                raise GateControlError("pending_command_blocks_conflicting_override")
            command_id = str(uuid.uuid4())
            prior = gate["observed_state"]
            prior_gate = deepcopy(gate)
            gate.update({
                "desired_state": target_state, "override_active": True,
                "pending_command_id": command_id,
                "control_status": "COMMAND_PENDING_SIMULATION_ONLY",
                "last_override_actor": str(actor)[:120],
                "last_override_reason": reason.strip(),
                "last_override_function": function_id,
            })
            self._append_gate_event(gate_id, prior_gate, actor, "override_requested", {
                "command_id": command_id, "gate_id": gate_id,
                "prior_observed_state": prior, "requested_state": target_state,
                "function_id": function_id, "reason": reason.strip(),
                "interlocks_checked": False, "physical_actuator_commanded": False,
                "decision": "pending_simulated_feedback_and_interlock_validation",
            })
            return {"status": "command_pending_simulation_only",
                    "command_id": command_id, "gate": deepcopy(gate),
                    "physical_actuator_commanded": False, "bypass_authorized": False}

    def record_simulated_feedback(self, *, gate_id: str, command_id: str,
                                  observed_state: str, interlocks_verified: bool,
                                  controller_id: str) -> dict:
        if not isinstance(controller_id, str) or not controller_id.startswith("SIMULATOR:"):
            raise GateControlError("only_explicit_simulator_feedback_is_supported")
        if observed_state not in {"OPEN", "CLOSED"}:
            raise GateControlError("feedback_state_invalid")
        if not isinstance(interlocks_verified, bool):
            raise GateControlError("interlocks_verified_must_be_boolean")
        with self._lock:
            gate = self._require_gate(gate_id)
            if not command_id or command_id != gate.get("pending_command_id"):
                raise GateControlError("stale_or_conflicting_command_feedback")
            expected = gate.get("desired_state")
            prior_gate = deepcopy(gate)
            gate["observed_state"] = observed_state
            gate["last_feedback_at"] = _iso()
            gate["interlocks_verified"] = interlocks_verified
            gate["pending_command_id"] = None
            if observed_state != expected or not interlocks_verified:
                gate["control_status"] = "HOLD_FAIL_CLOSED"
                gate["override_active"] = True
                decision = "hold"
            else:
                gate["control_status"] = "SIMULATED_STATE_CONFIRMED"
                decision = "simulated_state_confirmed_no_hardware_actuation"
            self._append_gate_event(gate_id, prior_gate, controller_id, "simulated_actuator_feedback", {
                "gate_id": gate_id, "command_id": command_id,
                "desired_state": expected, "observed_state": observed_state,
                "interlocks_verified": interlocks_verified,
                "decision": decision, "physical_actuator_commanded": False,
            })
            return {"status": gate["control_status"], "gate": deepcopy(gate),
                    "decision": decision, "physical_actuator_commanded": False}

    def _block_handoff(self, gate_id: str, actor: str, *,
                       status: str, event: str, error: str,
                       details: dict[str, Any]) -> None:
        gate = self._require_gate(gate_id)
        prior_gate = deepcopy(gate)
        gate["control_status"] = status
        self._append_gate_event(gate_id, prior_gate, actor, event, {
            "gate_id": gate_id, **details, "decision": "hold",
        })
        raise GateControlError(error)

    def release_override(self, *, gate_id: str, actor: str,
                         authorized: bool) -> dict:
        if not authorized:
            raise GateControlError("owner_authorization_required")
        with self._lock:
            gate = self._require_gate(gate_id)
            if gate.get("pending_command_id"):
                self._block_handoff(
                    gate_id, actor, status="HOLD_FEEDBACK_PENDING",
                    event="override_handoff_blocked_pending_feedback",
                    error="pending_actuator_feedback_blocks_handoff",
                    details={"pending_command_id": gate.get("pending_command_id")},
                )
            if gate.get("observed_state") not in {"OPEN", "CLOSED"} or not gate.get("interlocks_verified"):
                self._block_handoff(
                    gate_id, actor, status="HOLD_FAIL_CLOSED",
                    event="override_handoff_blocked_unverified_state",
                    error="state_and_interlocks_must_be_verified_before_handoff",
                    details={"observed_state": gate.get("observed_state"),
                             "interlocks_verified": gate.get("interlocks_verified") is True},
                )
            if gate.get("desired_state") != gate.get("observed_state"):
                prior_gate = deepcopy(gate)
                gate["control_status"] = "HOLD_STATE_CONFLICT"
                self._append_gate_event(
                    gate_id, prior_gate, actor, "override_handoff_blocked_state_conflict", {
                        "gate_id": gate_id,
                        "desired_state": gate.get("desired_state"),
                        "observed_state": gate.get("observed_state"),
                        "interlocks_verified": gate.get("interlocks_verified") is True,
                        "associated_program_id": gate.get("program_id"),
                        "decision": "hold",
                    },
                )
                raise GateControlError("desired_and_observed_state_must_match_before_handoff")
            if not isinstance(gate.get("program_id"), str) or not gate["program_id"].strip():
                self._block_handoff(
                    gate_id, actor, status="HOLD_PROGRAM_OWNERSHIP_UNVERIFIED",
                    event="override_handoff_blocked_program_identity",
                    error="associated_program_identity_required_before_handoff",
                    details={"associated_program_id": gate.get("program_id")},
                )
            mapped_functions = set(gate.get("affected_functions") or [])
            if gate_id == OUTSIDE_ACCESS_GATE_ID:
                mapped_functions.update({"access", "final_full_system_exploration"})
            if gate.get("last_override_function") not in mapped_functions:
                self._block_handoff(
                    gate_id, actor, status="HOLD_FUNCTION_MAPPING_UNVERIFIED",
                    event="override_handoff_blocked_function_mapping",
                    error="override_function_mapping_required_before_handoff",
                    details={"last_override_function": gate.get("last_override_function"),
                             "affected_functions": sorted(mapped_functions)},
                )
            prior_gate = deepcopy(gate)
            gate["override_active"] = False
            gate["control_status"] = "RETURNED_TO_ASSOCIATED_PROGRAM"
            self._append_gate_event(gate_id, prior_gate, actor, "override_released_program_handoff", {
                "gate_id": gate_id, "observed_state": gate["observed_state"],
                "interlocks_verified": True, "associated_program_id": gate.get("program_id"),
            })
            return {"status": gate["control_status"], "gate": deepcopy(gate)}

    def program_bypass_check(self, *, gate_id: str, program_id: str,
                             function_id: str) -> dict:
        """Evaluate whether an associated function may resume in simulation.

        This is a decision-only safety interlock. It never invokes an actuator
        and simulator feedback can never authorize a real-world function.
        """
        if not isinstance(program_id, str) or not program_id.strip() or len(program_id) > 120:
            raise GateControlError("associated_program_identity_required")
        if not isinstance(function_id, str) or not function_id.strip() or len(function_id) > 120:
            raise GateControlError("function_id_required")
        with self._lock:
            gate = self._require_gate(gate_id)
            hold_reason = None
            if gate.get("program_id") != program_id:
                hold_reason = "associated_program_identity_mismatch"
            elif gate.get("pending_command_id") is not None:
                hold_reason = "actuator_feedback_pending"
            elif gate.get("override_active"):
                hold_reason = "administrative_override_active"
            elif gate.get("observed_state") != "OPEN":
                hold_reason = "gate_not_verified_open"
            elif gate.get("interlocks_verified") is not True:
                hold_reason = "interlocks_not_verified"
            elif gate.get("last_override_function") != function_id:
                hold_reason = "override_function_mismatch"
            elif (
                function_id not in set(gate.get("affected_functions") or [])
                and not (gate_id == OUTSIDE_ACCESS_GATE_ID and function_id in {
                    "access", "final_full_system_exploration",
                })
            ):
                hold_reason = "affected_function_not_mapped"
            decision = "HOLD" if hold_reason else "ALLOW_SIMULATED_FUNCTION"
            self._append_event("system", "program_bypass_check", {
                "gate_id": gate_id, "program_id": program_id,
                "function_id": function_id, "decision": decision,
                "hold_reason": hold_reason,
                "override_active": bool(gate.get("override_active")),
                "pending_feedback": gate.get("pending_command_id") is not None,
                "observed_state": gate.get("observed_state"),
                "interlocks_verified": gate.get("interlocks_verified") is True,
                "operational_authorization": False,
                "physical_actuation_performed": False,
            }, gate_id=gate_id)
            return {
                "gate_id": gate_id, "program_id": program_id,
                "function_id": function_id, "decision": decision,
                "allowed_in_simulation": hold_reason is None,
                "operational_authorization": False,
                "hold_reason": hold_reason,
                "physical_actuation_performed": False,
            }

    def snapshot(self) -> dict:
        with self._lock:
            active = self._window_active()
            window = deepcopy(self._test_window)
            if window and window.get("status") == "ACTIVE" and not active:
                window["status"] = "EXPIRED"
            return {
                "schema_version": "greenco.clone-gate-control.v1",
                "clone_id": CLONE_ID, "master_concierge_connected": False,
                "mode": "SIMULATION_ONLY_NO_PHYSICAL_ACTUATION",
                "physical_actuation_enabled": False,
                "audit_persistence": (
                    self._audit_attempt_count > 0
                    and self._audit_durable_count == self._audit_attempt_count
                ),
                "audit_attempt_count": self._audit_attempt_count,
                "audit_durable_event_count": self._audit_durable_count,
                "audit_last_result": deepcopy(self._audit_last_result),
                "state_persistence": bool(self._state_store_ready), "gate_count": len(self._gates),
                "baseline_gate_ids": list(BASELINE_GATE_IDS),
                "outside_access_gate_id": OUTSIDE_ACCESS_GATE_ID,
                "outside_gate_default_state": "CLOSED",
                "outside_gate_observed_state": self._gates[OUTSIDE_ACCESS_GATE_ID]["observed_state"],
                "test_window": window, "test_window_active": active,
                "gates": [deepcopy(v) for v in self._gates.values()],
                "recent_events": deepcopy(self._events[-100:]),
            }


_CONTROLLER = GateControlProtocol()


def controller() -> GateControlProtocol:
    global _CONTROLLER
    if _CONTROLLER._state_store is None:
        try:
            import database
            if database.database_writes_enabled():
                import clone_gate_state_store
                _CONTROLLER = GateControlProtocol(state_store=clone_gate_state_store.protocol_store)
        except Exception as exc:
            raise GateControlError("durable_gate_controller_unavailable_fail_closed") from exc
    return _CONTROLLER
