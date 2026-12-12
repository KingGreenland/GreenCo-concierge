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

BASELINE_GATE_IDS = tuple(f"GATE-{number:04d}" for number in range(1, 38))
OUTSIDE_ACCESS_GATE_ID = "OUTSIDE-ACCESS-CONTROL"
CLONE_ID = "greenco-concierge-evolution-test"
MAX_TEST_WINDOW_SECONDS = 2 * 60 * 60
OPEN_GATE_ACCEPTANCE_ITEMS = (
    "physical_identity_and_site_location",
    "physical_label_and_zone_reconciliation",
    "associated_program_identity_and_ownership",
    "switch_and_actuator_identity_mapping",
    "controller_assignment_and_secure_communications",
    "interlock_and_function_specific_bypass_validation",
    "observed_feedback_and_authority_handback",
    "durable_state_and_audit_recovery",
    "independent_commissioning_and_retest",
)


class GateControlError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


class GateControlProtocol:
    """Fail-closed, auditable, in-memory gate-control state machine for simulation."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._program_handlers: dict[str, Any] = {}
        self._gates: dict[str, dict[str, Any]] = {
            gate_id: {
                "gate_id": gate_id, "kind": "internal_program_gate",
                "site_location": None, "site_zone": None, "physical_label": None,
                "controller_id": None, "inventory_status": "NOT_VISITED",
                "communications_status": "UNVERIFIED", "security_status": "UNVERIFIED",
                "bypass_status": "UNVERIFIED", "independent_review_status": "NOT_REVIEWED",
                "installation_status": "NOT_VERIFIED",
                "open_acceptance_items": list(OPEN_GATE_ACCEPTANCE_ITEMS),
                "observed_state": "UNKNOWN", "desired_state": None,
                "program_id": None, "switch_id": None, "actuator_id": None,
                "commissioning_status": "OPEN", "override_active": False, "controller_mode": "NORMAL_OPERATION", "authority_command_id": None,
                "interlocks_verified": False, "last_feedback_at": None,
                "pending_command_id": None, "program_override_event": None,
            }
            for gate_id in BASELINE_GATE_IDS
        }
        self._gates[OUTSIDE_ACCESS_GATE_ID] = {
            "gate_id": OUTSIDE_ACCESS_GATE_ID, "kind": "outside_access_boundary",
            "site_location": None, "site_zone": None, "physical_label": None,
            "controller_id": None, "inventory_status": "NOT_VISITED",
            "communications_status": "UNVERIFIED", "security_status": "UNVERIFIED",
            "bypass_status": "UNVERIFIED", "independent_review_status": "NOT_REVIEWED",
            "installation_status": "NOT_VERIFIED",
            "open_acceptance_items": list(OPEN_GATE_ACCEPTANCE_ITEMS),
            "observed_state": "UNKNOWN", "desired_state": "CLOSED",
            "program_id": None, "switch_id": None, "actuator_id": None,
            "commissioning_status": "OPEN", "override_active": False, "controller_mode": "NORMAL_OPERATION", "authority_command_id": None,
            "interlocks_verified": False, "last_feedback_at": None,
            "control_status": "DEFAULT_CLOSED_UNVERIFIED",
            "pending_command_id": None, "program_override_event": None,
        }
        self._test_window: dict[str, Any] | None = None
        self._events: list[dict[str, Any]] = []
        self._audit_attempt_count = 0
        self._audit_durable_count = 0
        self._audit_last_result: dict[str, Any] = {"recorded": False, "durable": False}
        self._append_event("system", "controller_initialized", {
            "clone_id": CLONE_ID, "outside_gate_default": "CLOSED",
            "physical_actuation_enabled": False,
        })

    def _append_event(self, actor: str, event: str, details: dict[str, Any]) -> None:
        event_id = str(uuid.uuid4())
        occurred_at = _iso()
        entry = {
            "event_id": event_id, "timestamp": occurred_at,
            "actor": str(actor)[:120], "event": event,
            "details": deepcopy(details),
        }
        self._audit_attempt_count += 1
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
            self._test_window["status"] = "EXPIRED"
            self._test_window["expired_at"] = _iso()
            outside = self._gates[OUTSIDE_ACCESS_GATE_ID]
            needs_close = (
                outside["observed_state"] != "CLOSED"
                or outside.get("pending_command_id") is not None
                or outside.get("desired_state") != "CLOSED"
            )
            outside["desired_state"] = "CLOSED"
            close_command_id = None
            if needs_close:
                close_command_id = str(uuid.uuid4())
                outside["pending_command_id"] = close_command_id
                outside["control_status"] = "CLOSE_REQUIRED_FEEDBACK_UNVERIFIED"
            self._append_event("system", "final_test_window_expired_close_requested", {
                "window_id": self._test_window["window_id"],
                "outside_gate_observed_state": outside["observed_state"],
                "close_command_id": close_command_id,
                "close_feedback_required": needs_close,
                "physical_close_performed": False,
            })
        return False

    def open_final_test_window(self, *, actor: str, authorized: bool,
                               reason: str, duration_seconds: int = 1800) -> dict:
        if authorized is not True:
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
            self._append_event(actor, "final_test_window_opened", self._test_window)
            return deepcopy(self._test_window)

    def close_final_test_window(self, *, actor: str, authorized: bool,
                                reason: str = "test window closed") -> dict:
        if authorized is not True:
            raise GateControlError("owner_authorization_required")
        with self._lock:
            if not self._test_window:
                raise GateControlError("no_test_window")
            self._test_window["status"] = "CLOSED"
            self._test_window["closed_at"] = _iso()
            self._test_window["closed_by"] = str(actor)[:120]
            self._test_window["close_reason"] = str(reason)[:300]
            outside = self._gates[OUTSIDE_ACCESS_GATE_ID]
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
            self._append_event(actor, "final_test_window_closed", {
                "window_id": self._test_window["window_id"],
                "outside_gate_observed_state": outside["observed_state"],
                "close_command_id": close_command_id,
                "close_feedback_required": needs_close_confirmation,
                "physical_close_performed": False,
            })
            return {"window": deepcopy(self._test_window),
                    "outside_gate": deepcopy(outside),
                    "physical_close_performed": False}

    def request_override(self, *, gate_id: str, action: str, actor: str,
                         authorized: bool, reason: str,
                         function_id: str = "access") -> dict:
        if authorized is not True:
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
                final_test_open = self._window_active() and function_id == "final_full_system_exploration"
                access_open = function_id == "access"
                if not (final_test_open or access_open):
                    raise GateControlError("outside_gate_open_requires_authorized_access_or_active_final_test_window")
            if gate["observed_state"] == "UNKNOWN" and target_state == "OPEN":
                raise GateControlError("unknown_observed_state_fails_closed")
            if target_state == "OPEN" and not gate.get("interlocks_verified"):
                raise GateControlError("interlocks_must_be_verified_before_open_request")
            pending_program_event = gate.get("program_override_event")
            if (isinstance(pending_program_event, dict)
                    and pending_program_event.get("status") == "PENDING_PROGRAM_ACKNOWLEDGEMENT"):
                raise GateControlError("pending_program_acknowledgement_blocks_conflicting_override")
            if gate.get("pending_command_id"):
                raise GateControlError("pending_command_blocks_conflicting_override")
            command_id = str(uuid.uuid4())
            prior = gate["observed_state"]
            program_id = gate.get("program_id")
            # Only create a routable acknowledgement event when an owning program
            # is actually assigned. Unmapped gates remain unverified and cannot
            # return control to a program (release_override enforces that hold).
            program_event = ({
                "event_id": str(uuid.uuid4()),
                "command_id": command_id,
                "gate_id": gate_id,
                "program_id": program_id,
                "affected_function_id": function_id,
                "requested_state": target_state,
                "authority_state": "CONTROLLER_OVERRIDE",
                "authority_command_id": command_id,
                "reason": reason.strip(),
                "requested_by": str(actor)[:120],
                "requested_at": _iso(),
                "required_program_action": "RUN_FUNCTION_SPECIFIC_BYPASS_CHECK_OR_HOLD_FUNCTION",
                "status": "PENDING_PROGRAM_ACKNOWLEDGEMENT",
                "program_decision": None,
                "bypass_checks_passed": None,
                "acknowledged_at": None,
            } if isinstance(program_id, str) and program_id.strip() else None)
            gate.update({
                "desired_state": target_state, "override_active": True, "controller_mode": "CONTROLLER_OVERRIDE", "authority_command_id": command_id,
                "pending_command_id": command_id,
                "program_override_event": program_event,
                "control_status": "COMMAND_PENDING_SIMULATION_ONLY",
                "last_override_actor": str(actor)[:120],
                "last_override_reason": reason.strip(),
                "last_override_function": function_id,
            })
            self._append_event(actor, "override_requested", {
                "command_id": command_id, "gate_id": gate_id,
                "prior_observed_state": prior, "requested_state": target_state,
                "function_id": function_id, "reason": reason.strip(),
                "interlocks_checked": False, "physical_actuator_commanded": False,
                "decision": "pending_simulated_feedback_and_interlock_validation",
            })
            return {"status": "command_pending_simulation_only",
                    "command_id": command_id, "controller_mode": gate["controller_mode"],
                    "gate": deepcopy(gate),
                    "physical_actuator_commanded": False, "bypass_authorized": False}

    def record_simulated_feedback(self, *, gate_id: str, command_id: str,
                                  observed_state: str, interlocks_verified: bool,
                                  controller_id: str) -> dict:
        if (not isinstance(controller_id, str) or not controller_id.startswith("SIMULATOR:")
                or not controller_id.split(":", 1)[1].strip()):
            raise GateControlError("only_explicit_simulator_feedback_is_supported")
        if not isinstance(observed_state, str) or observed_state not in {"OPEN", "CLOSED"}:
            raise GateControlError("feedback_state_invalid")
        if not isinstance(interlocks_verified, bool):
            raise GateControlError("interlocks_verified_must_be_boolean")
        with self._lock:
            gate = self._require_gate(gate_id)
            if not command_id or command_id != gate.get("pending_command_id"):
                raise GateControlError("stale_or_conflicting_command_feedback")
            expected = gate.get("desired_state")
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
            self._append_event(controller_id, "simulated_actuator_feedback", {
                "gate_id": gate_id, "command_id": command_id,
                "desired_state": expected, "observed_state": observed_state,
                "interlocks_verified": interlocks_verified,
                "decision": decision, "physical_actuator_commanded": False,
            })
            return {"status": gate["control_status"], "gate": deepcopy(gate),
                    "decision": decision, "physical_actuator_commanded": False}

    def acknowledge_program_override(self, *, gate_id: str, command_id: str,
                                     program_id: str, decision: str,
                                     bypass_checks_passed: bool) -> dict:
        """Record the owning program's function-specific bypass/hold decision."""
        if not isinstance(program_id, str) or not program_id.strip():
            raise GateControlError("associated_program_identity_required")
        if not isinstance(decision, str) or decision not in {"BYPASS_CHECK_PASSED", "FUNCTION_HELD", "SAFETY_HOLD"}:
            raise GateControlError("program_override_decision_invalid")
        if not isinstance(bypass_checks_passed, bool):
            raise GateControlError("bypass_check_result_must_be_boolean")
        with self._lock:
            gate = self._require_gate(gate_id)
            event = gate.get("program_override_event")
            if not isinstance(event, dict) or event.get("status") != "PENDING_PROGRAM_ACKNOWLEDGEMENT":
                raise GateControlError("no_pending_program_override_acknowledgement")
            if (command_id != event.get("command_id")
                    or gate.get("pending_command_id") not in {None, command_id}):
                raise GateControlError("stale_or_conflicting_program_acknowledgement")
            if program_id != gate.get("program_id") or program_id != event.get("program_id"):
                raise GateControlError("program_identity_mismatch")
            if decision == "BYPASS_CHECK_PASSED" and bypass_checks_passed is not True:
                raise GateControlError("bypass_pass_decision_requires_positive_check")
            if decision in {"FUNCTION_HELD", "SAFETY_HOLD"} and bypass_checks_passed is not False:
                raise GateControlError("held_function_requires_bypass_not_passed")
            event.update({
                "status": "ACKNOWLEDGED",
                "program_decision": decision,
                "bypass_checks_passed": bypass_checks_passed,
                "acknowledged_at": _iso(),
            })
            self._append_event(program_id, "associated_program_override_acknowledged", {
                "gate_id": gate_id, "command_id": command_id,
                "affected_function_id": event["affected_function_id"],
                "decision": decision, "bypass_checks_passed": bypass_checks_passed,
            })
            return {"status": event["status"], "program_override_event": deepcopy(event),
                    "physical_actuator_commanded": False}

    def register_program_handler(self, *, program_id: str, handler) -> dict:
        """Register an in-process handler for one exact associated program identity."""
        if not isinstance(program_id, str) or not program_id.strip() or len(program_id) > 120:
            raise GateControlError("associated_program_identity_required")
        if not callable(handler):
            raise GateControlError("program_handler_must_be_callable")
        with self._lock:
            self._program_handlers[program_id] = handler
        return {"registered": True, "program_id": program_id}

    def dispatch_pending_program_override(self, *, gate_id: str) -> dict:
        """Deliver one pending event to its exact local program handler, if registered."""
        with self._lock:
            gate = self._require_gate(gate_id)
            event = deepcopy(gate.get("program_override_event"))
            if not isinstance(event, dict) or event.get("status") != "PENDING_PROGRAM_ACKNOWLEDGEMENT":
                raise GateControlError("no_pending_program_override_acknowledgement")
            program_id = event.get("program_id")
            handler = self._program_handlers.get(program_id) if isinstance(program_id, str) else None
            if handler is None:
                event["dispatch_status"] = "BLOCKED_PROGRAM_HANDLER_NOT_REGISTERED"
                gate["program_override_event"]["dispatch_status"] = event["dispatch_status"]
                self._append_event("system", "associated_program_override_dispatch_blocked", {
                    "gate_id": gate_id, "command_id": event.get("command_id"),
                    "program_id": program_id, "reason": "program_handler_not_registered",
                })
                return {"status": event["dispatch_status"], "program_override_event": event,
                        "physical_actuator_commanded": False}
        try:
            response = handler(event)
            if not isinstance(response, dict):
                raise GateControlError("program_handler_response_invalid")
            ack = self.acknowledge_program_override(
                gate_id=gate_id,
                command_id=event["command_id"],
                program_id=program_id,
                decision=response.get("decision"),
                bypass_checks_passed=response.get("bypass_checks_passed"),
            )
            return {"status": "PROGRAM_ACKNOWLEDGED", "acknowledgement": ack,
                    "physical_actuator_commanded": False}
        except Exception as exc:
            with self._lock:
                current = self._require_gate(gate_id).get("program_override_event")
                if isinstance(current, dict) and current.get("command_id") == event.get("command_id"):
                    current["dispatch_status"] = "PROGRAM_HANDLER_FAILED_HOLD"
                    current["dispatch_error_type"] = type(exc).__name__
                    self._require_gate(gate_id)["control_status"] = "HOLD_PROGRAM_ACKNOWLEDGEMENT_REQUIRED"
                    self._append_event("system", "associated_program_override_dispatch_failed", {
                        "gate_id": gate_id, "command_id": event.get("command_id"),
                        "program_id": program_id, "error_type": type(exc).__name__,
                    })
            return {"status": "PROGRAM_HANDLER_FAILED_HOLD",
                    "error_type": type(exc).__name__,
                    "physical_actuator_commanded": False}

    def authorize_program_gate_command(self, *, gate_id: str, program_id: str,
                                       command_id: str, requested_state: str) -> dict:
        """Single enforcement point for an owning program's gate-command adapter."""
        if not isinstance(program_id, str) or not program_id.strip():
            raise GateControlError("associated_program_identity_required")
        if not isinstance(command_id, str) or not command_id.strip():
            raise GateControlError("program_command_identity_required")
        if not isinstance(requested_state, str) or requested_state not in {"OPEN", "CLOSED"}:
            raise GateControlError("program_gate_state_invalid")
        with self._lock:
            gate = self._require_gate(gate_id)
            if program_id != gate.get("program_id"):
                raise GateControlError("program_identity_mismatch")
            if gate.get("controller_mode") == "CONTROLLER_OVERRIDE" or gate.get("override_active"):
                self._append_event(program_id, "program_gate_command_blocked_by_controller_authority", {
                    "gate_id": gate_id, "program_command_id": command_id,
                    "controller_command_id": gate.get("authority_command_id"),
                    "requested_state": requested_state,
                })
                raise GateControlError("controller_authority_active_program_command_blocked")
            if gate.get("controller_mode") != "NORMAL_OPERATION":
                raise GateControlError("gate_authority_state_unverified")
            self._append_event(program_id, "program_gate_command_authorized", {
                "gate_id": gate_id, "program_command_id": command_id,
                "requested_state": requested_state,
            })
            return {"authorized": True, "gate_id": gate_id, "program_id": program_id,
                    "command_id": command_id, "requested_state": requested_state,
                    "physical_actuator_commanded": False}

    def release_override(self, *, gate_id: str, actor: str,
                         authorized: bool) -> dict:
        """Request NORMAL OPERATION and require an explicit owning-program handback ACK."""
        if authorized is not True:
            raise GateControlError("owner_authorization_required")
        with self._lock:
            gate = self._require_gate(gate_id)
            if gate.get("pending_command_id"):
                raise GateControlError("pending_actuator_feedback_blocks_handoff")
            if gate.get("observed_state") not in {"OPEN", "CLOSED"} or not gate.get("interlocks_verified"):
                gate["control_status"] = "HOLD_FAIL_CLOSED"
                raise GateControlError("state_and_interlocks_must_be_verified_before_handoff")
            if not isinstance(gate.get("program_id"), str) or not gate["program_id"].strip():
                gate["control_status"] = "HOLD_PROGRAM_OWNERSHIP_UNVERIFIED"
                raise GateControlError("associated_program_identity_required_before_handoff")
            program_event = gate.get("program_override_event")
            if not isinstance(program_event, dict) or program_event.get("status") != "ACKNOWLEDGED":
                gate["control_status"] = "HOLD_PROGRAM_ACKNOWLEDGEMENT_REQUIRED"
                raise GateControlError("associated_program_override_acknowledgement_required")
            if program_event.get("program_id") != gate.get("program_id"):
                gate["control_status"] = "HOLD_PROGRAM_OWNERSHIP_UNVERIFIED"
                raise GateControlError("program_identity_mismatch")
            program_id = gate["program_id"]
            handler = self._program_handlers.get(program_id)
            if handler is None:
                gate["control_status"] = "HOLD_PROGRAM_HANDOFF_ACKNOWLEDGEMENT_REQUIRED"
                self._append_event(actor, "normal_operation_handoff_blocked", {
                    "gate_id": gate_id, "program_id": program_id,
                    "command_id": program_event.get("command_id"),
                    "reason": "program_handler_not_registered",
                })
                raise GateControlError("owning_program_handoff_handler_not_registered")
            handoff_event = {
                "action": "NORMAL_OPERATION_HAND_BACK",
                "authority_state": "NORMAL_OPERATION_PENDING",
                "gate_id": gate_id, "program_id": program_id,
                "command_id": program_event.get("command_id"),
                "affected_function_id": program_event.get("affected_function_id"),
                "observed_state": gate["observed_state"],
                "interlocks_verified": True,
                "required_program_action": "ACKNOWLEDGE_GATE_COMMAND_AUTHORITY_RESTORED",
            }
            gate["controller_mode"] = "NORMAL_OPERATION_HANDOFF_PENDING"
            gate["control_status"] = "HANDOFF_ACKNOWLEDGEMENT_PENDING"
        try:
            response = handler(deepcopy(handoff_event))
            if (not isinstance(response, dict)
                    or response.get("authority_returned") is not True
                    or response.get("program_id") != program_id
                    or response.get("command_id") != handoff_event["command_id"]):
                raise GateControlError("owning_program_handoff_acknowledgement_invalid")
        except Exception as exc:
            with self._lock:
                gate = self._require_gate(gate_id)
                gate["controller_mode"] = "CONTROLLER_OVERRIDE"
                gate["override_active"] = True
                gate["control_status"] = "HOLD_PROGRAM_HANDOFF_ACKNOWLEDGEMENT_REQUIRED"
                self._append_event("system", "normal_operation_handoff_failed", {
                    "gate_id": gate_id, "program_id": program_id,
                    "command_id": handoff_event["command_id"],
                    "error_type": type(exc).__name__,
                })
            raise GateControlError("owning_program_handoff_acknowledgement_required") from exc
        with self._lock:
            gate = self._require_gate(gate_id)
            if gate.get("authority_command_id") != handoff_event["command_id"]:
                gate["controller_mode"] = "CONTROLLER_OVERRIDE"
                gate["override_active"] = True
                raise GateControlError("stale_or_conflicting_program_handoff_acknowledgement")
            gate["override_active"] = False
            gate["controller_mode"] = "NORMAL_OPERATION"
            gate["authority_command_id"] = None
            gate["control_status"] = "RETURNED_TO_ASSOCIATED_PROGRAM"
            program_event["handoff_status"] = "ACKNOWLEDGED"
            program_event["handed_back_at"] = _iso()
            self._append_event(actor, "override_released_program_handoff", {
                "gate_id": gate_id, "observed_state": gate["observed_state"],
                "interlocks_verified": True, "associated_program_id": program_id,
                "program_override_acknowledged": True,
                "program_handoff_acknowledged": True,
                "program_decision": program_event.get("program_decision"),
            })
            return {"status": gate["control_status"], "controller_mode": gate["controller_mode"],
                    "gate": deepcopy(gate)}


    def diagnose_gate(self, gate_id: str) -> dict:
        """Audit one gate record for missing evidence; never probes or actuates hardware."""
        with self._lock:
            gate = self._require_gate(gate_id)
            requirements = {
                "physical_site_location": bool(gate.get("site_location")),
                "site_zone_or_building": bool(gate.get("site_zone")),
                "physical_gate_label": bool(gate.get("physical_label")),
                "associated_program_identity": bool(gate.get("program_id")),
                "controller_authority_state": gate.get("controller_mode") in {
                    "NORMAL_OPERATION", "CONTROLLER_OVERRIDE"
                },
                "owning_program_override_handler_registered": bool(
                    isinstance(gate.get("program_id"), str)
                    and callable(self._program_handlers.get(gate.get("program_id")))
                ),
                "switch_mapping": bool(gate.get("switch_id")),
                "actuator_mapping": bool(gate.get("actuator_id")),
                "controller_assignment": bool(gate.get("controller_id")),
                "secure_communications_verification": gate.get("communications_status") == "VERIFIED",
                "controller_security_review": gate.get("security_status") == "VERIFIED",
                "function_specific_bypass_validation": gate.get("bypass_status") == "VERIFIED",
                "observed_state_feedback": gate.get("observed_state") in {"OPEN", "CLOSED"},
                "interlock_verification": gate.get("interlocks_verified") is True,
                "independent_review": gate.get("independent_review_status") == "VERIFIED",
                "commissioning_acceptance": gate.get("commissioning_status") == "VERIFIED",
            }
            missing = [name for name, passed in requirements.items() if not passed]
            if not self.snapshot_persistence_status()["state_persistence"]:
                missing.append("durable_gate_state_and_restart_recovery")
            if not self.snapshot_persistence_status()["audit_persistence"]:
                missing.append("durable_gate_audit_evidence")
            status = "BLOCKED" if missing else "VERIFIED"
            return {
                "gate_id": gate_id,
                "status": status,
                "diagnostic_type": "source_record_completeness_only",
                "physical_inspection_performed": False,
                "physical_actuation_performed": False,
                "configuration_revision": None,
                "diagnosed_at": _iso(),
                "required_dependencies": list(requirements),
                "missing_or_unverified": missing,
                "recommended_work_order_id": f"{gate_id}-GATE-REMEDIATION",
                "evidence_reference": None,
            }

    def snapshot_persistence_status(self) -> dict:
        """Return persistence facts without claiming that in-memory state is durable."""
        return {
            "state_persistence": False,
            "audit_persistence": (
                self._audit_attempt_count > 0
                and self._audit_durable_count == self._audit_attempt_count
            ),
        }

    def diagnose_all(self) -> list[dict]:
        with self._lock:
            return [self.diagnose_gate(gate_id) for gate_id in self._gates]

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
                "state_persistence": False, "gate_count": len(self._gates),
                "baseline_gate_ids": list(BASELINE_GATE_IDS),
                "outside_access_gate_id": OUTSIDE_ACCESS_GATE_ID,
                "outside_gate_default_state": "CLOSED",
                "outside_gate_observed_state": self._gates[OUTSIDE_ACCESS_GATE_ID]["observed_state"],
                "test_window": window, "test_window_active": active,
                "gates": [deepcopy(v) for v in self._gates.values()],
                "controller_authority_modes": {
                    "OPEN": "controller commands gate open",
                    "CLOSED": "controller commands gate closed and holds it closed",
                    "NORMAL_OPERATION": "controller hands authority back to the assigned owning program",
                },
                "gate_diagnostics": self.diagnose_all(),
                "recent_events": deepcopy(self._events[-100:]),
            }


_CONTROLLER = GateControlProtocol()


def controller() -> GateControlProtocol:
    return _CONTROLLER
