"""Shared three-state gate contract and evidence-backed capability policy.

This module is the common control framework used by the Concierge Station.
It deliberately has no generic bypass and no default actuator registrations:
each real gate must be mapped to its owning subsystem and independently tested.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Callable, Protocol
import threading
from uuid import uuid4


class GateState(str, Enum):
    NORMAL_OPERATIONAL = "NORMAL_OPERATIONAL"
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class CapabilityClass(str, Enum):
    UNCLASSIFIED = "UNCLASSIFIED"
    BASE = "BASE"
    OPTIONAL = "OPTIONAL"
    MANDATORY_SECURITY = "MANDATORY_SECURITY"


class GateActuatorError(RuntimeError):
    pass


@dataclass(frozen=True)
class GateSpec:
    gate_id: str
    authority: str
    supported_states: tuple[GateState, ...] = (
        GateState.NORMAL_OPERATIONAL, GateState.OPEN, GateState.CLOSED,
    )
    capability_class: CapabilityClass = CapabilityClass.UNCLASSIFIED
    classification_evidence: str | None = None
    dependencies: tuple[str, ...] = ()
    max_open_seconds: int = 1800


class GateActuator(Protocol):
    def set_state(self, state: GateState, *, actor: str, purpose: str,
                  expires_at: str | None, approval_ref: str) -> None: ...
    def get_state(self) -> GateState: ...


class GateActuatorRegistry:
    """Typed dispatcher; only explicitly registered subsystem adapters can act."""

    def __init__(self, *, authorize_owner: Callable[[str], bool],
                 audit: Callable[[str, dict, str, str], None]) -> None:
        self._authorize_owner = authorize_owner
        self._audit = audit
        self._specs: dict[str, GateSpec] = {}
        self._actuators: dict[str, GateActuator] = {}
        self._locks: dict[str, threading.RLock] = {}

    def register(self, spec: GateSpec, actuator: GateActuator) -> None:
        if not isinstance(spec, GateSpec):
            raise GateActuatorError("gate_spec_required")
        if (not isinstance(spec.gate_id, str) or not spec.gate_id.strip()
                or not isinstance(spec.authority, str) or not spec.authority.strip()):
            raise GateActuatorError("gate_identity_and_authority_required")
        if spec.gate_id in self._specs:
            raise GateActuatorError("gate_already_registered")
        if not callable(getattr(actuator, "set_state", None)) or not callable(getattr(actuator, "get_state", None)):
            raise GateActuatorError("gate_actuator_interface_incomplete")
        if (isinstance(spec.max_open_seconds, bool) or not isinstance(spec.max_open_seconds, int)
                or not 1 <= spec.max_open_seconds <= 86400):
            raise GateActuatorError("gate_open_duration_limit_invalid")
        if not isinstance(spec.capability_class, CapabilityClass):
            raise GateActuatorError("unknown_capability_class")
        if spec.capability_class != CapabilityClass.UNCLASSIFIED and not (
            isinstance(spec.classification_evidence, str)
            and spec.classification_evidence.strip()
        ):
            raise GateActuatorError("classification_evidence_required")
        if (not isinstance(spec.supported_states, tuple)
                or any(not isinstance(state, GateState) for state in spec.supported_states)
                or set(spec.supported_states) != set(GateState)):
            raise GateActuatorError("all_three_gate_states_required")
        if (not isinstance(spec.dependencies, tuple)
                or any(not isinstance(item, str) or not item.strip() for item in spec.dependencies)):
            raise GateActuatorError("gate_dependencies_invalid")
        self._specs[spec.gate_id] = spec
        self._actuators[spec.gate_id] = actuator
        self._locks[spec.gate_id] = threading.RLock()

    def inventory(self) -> list[dict]:
        return [{
            "gate_id": spec.gate_id,
            "authority": spec.authority,
            "supported_states": [state.value for state in spec.supported_states],
            "capability_class": spec.capability_class.value,
            "classification_evidence": spec.classification_evidence,
            "dependencies": list(spec.dependencies),
            "actuator_registered": spec.gate_id in self._actuators,
        } for spec in self._specs.values()]

    def set_state(self, *, gate_id: str, state: str, actor: str,
                  purpose: str = "", expires_at: str | None = None,
                  approval_ref: str = "") -> dict:
        lock = self._locks.get(gate_id)
        if lock is None:
            return self._set_state_locked(
                gate_id=gate_id, state=state, actor=actor, purpose=purpose,
                expires_at=expires_at, approval_ref=approval_ref,
            )
        with lock:
            return self._set_state_locked(
                gate_id=gate_id, state=state, actor=actor, purpose=purpose,
                expires_at=expires_at, approval_ref=approval_ref,
            )

    def _set_state_locked(self, *, gate_id: str, state: str, actor: str,
                          purpose: str = "", expires_at: str | None = None,
                          approval_ref: str = "") -> dict:
        try:
            requested = GateState(state)
        except (ValueError, TypeError):
            raise GateActuatorError("unknown_gate_state") from None
        spec = self._specs.get(gate_id)
        actuator = self._actuators.get(gate_id)
        if spec is None or actuator is None:
            raise GateActuatorError("gate_actuator_not_registered")
        if not self._authorize_owner(actor):
            raise PermissionError("configured_owner_required")
        if requested not in spec.supported_states:
            raise GateActuatorError("state_not_supported_by_owner_adapter")
        if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 180:
            raise GateActuatorError("approval_reference_required")
        if requested == GateState.OPEN:
            if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 500:
                raise GateActuatorError("bounded_open_purpose_required")
            if expires_at is None or (isinstance(expires_at, str) and not expires_at.strip()):
                raise GateActuatorError("open_expiry_required")
            if not isinstance(expires_at, str):
                raise GateActuatorError("open_expiry_invalid")
            try:
                expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            except (AttributeError, TypeError, ValueError):
                raise GateActuatorError("open_expiry_invalid") from None
            if expiry.tzinfo is None:
                raise GateActuatorError("open_expiry_timezone_required")
            now = datetime.now(expiry.tzinfo)
            if expiry <= now:
                raise GateActuatorError("open_expiry_must_be_future")
            if expiry - now > timedelta(seconds=spec.max_open_seconds):
                raise GateActuatorError("open_expiry_exceeds_gate_limit")
        else:
            if expires_at is not None:
                raise GateActuatorError("expiry_only_allowed_for_open")
            if purpose and len(purpose) > 500:
                raise GateActuatorError("purpose_too_long")

        correlation_id = "gate-" + uuid4().hex
        previous = None
        try:
            previous = actuator.get_state()
            self._audit("gate_state_requested", {
                "gate_id": gate_id, "previous_state": previous.value,
                "requested_state": requested.value, "purpose": purpose,
                "approval_ref": approval_ref, "correlation_id": correlation_id,
            }, actor, correlation_id)
            actuator.set_state(
                requested, actor=actor, purpose=purpose,
                expires_at=expires_at, approval_ref=approval_ref,
            )
            actual = actuator.get_state()
            if actual != requested:
                raise GateActuatorError("gate_state_readback_mismatch")
            self._audit("gate_state_verified", {
                "gate_id": gate_id, "previous_state": previous.value,
                "resulting_state": actual.value, "approval_ref": approval_ref,
                "correlation_id": correlation_id,
            }, actor, correlation_id)
            return {
                "gate_id": gate_id, "state": actual.value,
                "previous_state": previous.value, "verified": True,
                "correlation_id": correlation_id,
            }
        except Exception as exc:
            try:
                actual_state = actuator.get_state()
                actual = actual_state.value
            except Exception:
                actual_state = None
                actual = "UNKNOWN"

            # A failed transition must never leave a gate OPEN. This includes
            # an adapter that changes its subsystem and then raises, and a
            # failed close/normalization request whose read-back is still OPEN.
            compensation = "not_required"
            if requested == GateState.OPEN or previous == GateState.OPEN or actual == GateState.OPEN:
                try:
                    actuator.set_state(
                        GateState.CLOSED, actor=actor,
                        purpose="fail-closed compensation after unsuccessful transition",
                        expires_at=None, approval_ref=approval_ref,
                    )
                    compensated_state = actuator.get_state()
                    if compensated_state != GateState.CLOSED:
                        raise GateActuatorError("gate_state_compensation_readback_mismatch")
                    actual = compensated_state.value
                    compensation = "closed_and_verified"
                    self._audit("gate_state_compensated_closed", {
                        "gate_id": gate_id, "requested_state": requested.value,
                        "resulting_state": actual, "approval_ref": approval_ref,
                        "correlation_id": correlation_id,
                    }, actor, correlation_id)
                except Exception as compensation_exc:
                    compensation = "failed"
                    try:
                        actual = actuator.get_state().value
                    except Exception:
                        actual = "UNKNOWN"
                    try:
                        self._audit("gate_state_compensation_failed", {
                            "gate_id": gate_id, "requested_state": requested.value,
                            "actual_state": actual,
                            "error": type(compensation_exc).__name__,
                            "correlation_id": correlation_id,
                        }, actor, correlation_id)
                    except Exception:
                        pass

            try:
                self._audit("gate_state_failed", {
                    "gate_id": gate_id, "previous_state": previous.value if previous else "UNKNOWN",
                    "requested_state": requested.value, "actual_state": actual,
                    "compensation": compensation,
                    "error": type(exc).__name__, "correlation_id": correlation_id,
                }, actor, correlation_id)
            except Exception:
                pass
            if isinstance(exc, (GateActuatorError, PermissionError)):
                raise
            raise GateActuatorError("gate_actuation_failed") from exc


def classify_capability(*, capability_class: str, evidence_ref: str,
                        dependencies: tuple[str, ...] = ()) -> dict:
    """Require traceable evidence before a gate/capability is classified."""
    try:
        classification = CapabilityClass(capability_class)
    except (ValueError, TypeError):
        raise GateActuatorError("unknown_capability_class") from None
    if classification == CapabilityClass.UNCLASSIFIED:
        if evidence_ref:
            raise GateActuatorError("unclassified_item_must_remain_unproven")
        return {"capability_class": classification.value, "evidence_ref": None,
                "dependencies": list(dependencies)}
    if not isinstance(evidence_ref, str) or not evidence_ref.strip():
        raise GateActuatorError("classification_evidence_required")
    return {"capability_class": classification.value,
            "evidence_ref": evidence_ref.strip(),
            "dependencies": sorted(set(dependencies))}


def evaluate_capability(*, capability_class: str, identity_verified: bool,
                        safety_passed: bool, license_active: bool = False,
                        permission_granted: bool = False,
                        consent_granted: bool = False) -> dict:
    """Keep base, paid entitlements, consent and mandatory security independent."""
    try:
        classification = CapabilityClass(capability_class)
    except (ValueError, TypeError):
        raise GateActuatorError("unknown_capability_class") from None
    if classification == CapabilityClass.UNCLASSIFIED:
        return {"allowed": False, "required": False, "reason": "classification_unverified"}
    if classification == CapabilityClass.MANDATORY_SECURITY:
        return {"allowed": bool(identity_verified and safety_passed),
                "required": True, "license_required": False,
                "reason": "mandatory_security_control"}
    if classification == CapabilityClass.BASE:
        return {"allowed": bool(identity_verified and safety_passed),
                "required": True, "license_required": False,
                "reason": "base_functionality"}
    checks = {
        "identity_verified": identity_verified,
        "license_active": license_active,
        "permission_granted": permission_granted,
        "consent_granted": consent_granted,
        "safety_passed": safety_passed,
    }
    missing = [name for name, passed in checks.items() if passed is not True]
    return {"allowed": not missing, "required": False,
            "license_required": True, "reason": "optional_entitlement",
            "missing": missing}


_registry: GateActuatorRegistry | None = None


def _default_registry() -> GateActuatorRegistry:
    global _registry
    if _registry is None:
        import owner_auth
        import clone_supervisor_store

        def audit(event: str, details: dict, actor: str, correlation_id: str) -> None:
            clone_supervisor_store.audit(
                event, {**details, "correlation_id": correlation_id},
                actor=actor, window_id=correlation_id,
            )

        _registry = GateActuatorRegistry(
            authorize_owner=lambda actor: (
                isinstance(actor, str)
                and actor.strip().lower() in owner_auth.allowed_emails()
            ),
            audit=audit,
        )
    return _registry


def register_gate_actuator(spec: GateSpec, actuator: GateActuator) -> None:
    """Register a real owner-subsystem adapter; call only from its Clone module."""
    _default_registry().register(spec, actuator)


def gate_actuator_inventory() -> list[dict]:
    return _default_registry().inventory()


def set_gate_state(*, gate_id: str, state: str, actor: str,
                   purpose: str = "", expires_at: str | None = None,
                   approval_ref: str = "") -> dict:
    return _default_registry().set_state(
        gate_id=gate_id, state=state, actor=actor, purpose=purpose,
        expires_at=expires_at, approval_ref=approval_ref,
    )
