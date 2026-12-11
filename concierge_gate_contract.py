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
    requires_exploration_window: bool = False
    safe_state: GateState = GateState.CLOSED


class GateActuator(Protocol):
    def set_state(self, state: GateState, *, actor: str, purpose: str,
                  expires_at: str | None, approval_ref: str) -> None: ...
    def get_state(self) -> GateState: ...


class GateActuatorRegistry:
    """Typed dispatcher; only explicitly registered subsystem adapters can act."""

    def __init__(self, *, authorize_owner: Callable[[str], bool],
                 audit: Callable[[str, dict, str, str], None],
                 authorize_open_window: Callable[[str, str], bool] | None = None) -> None:
        self._authorize_owner = authorize_owner
        self._audit = audit
        # A missing window authority always denies gates that require one.
        self._authorize_open_window = authorize_open_window or (lambda _gate_id, _approval_ref: False)
        self._specs: dict[str, GateSpec] = {}
        self._actuators: dict[str, GateActuator] = {}
        self._locks: dict[str, threading.RLock] = {}
        self._open_expiries: dict[str, dict] = {}

    def register(self, spec: GateSpec, actuator: GateActuator) -> None:
        if not spec.gate_id or not spec.authority:
            raise GateActuatorError("gate_identity_and_authority_required")
        if spec.gate_id == "OUTSIDE-ACCESS-CONTROL" and not spec.requires_exploration_window:
            raise GateActuatorError("outside_gate_requires_exploration_window_policy")
        if spec.gate_id == "OUTSIDE-ACCESS-CONTROL" and spec.safe_state != GateState.CLOSED:
            raise GateActuatorError("outside_gate_safe_state_must_be_closed")
        if spec.gate_id == "OUTSIDE-ACCESS-CONTROL" and spec.max_open_seconds > 1800:
            raise GateActuatorError("outside_gate_open_duration_limit_exceeded")
        if spec.gate_id in self._specs:
            raise GateActuatorError("gate_already_registered")
        if isinstance(spec.max_open_seconds, bool) or not isinstance(spec.max_open_seconds, int) or not 1 <= spec.max_open_seconds <= 86400:
            raise GateActuatorError("gate_open_duration_limit_invalid")
        if spec.capability_class != CapabilityClass.UNCLASSIFIED and not (
            isinstance(spec.classification_evidence, str)
            and spec.classification_evidence.strip()
        ):
            raise GateActuatorError("classification_evidence_required")
        if set(spec.supported_states) != set(GateState):
            raise GateActuatorError("all_three_gate_states_required")
        if spec.safe_state not in spec.supported_states:
            raise GateActuatorError("gate_safe_state_not_supported")
        try:
            observed = actuator.get_state()
        except Exception as exc:
            raise GateActuatorError("gate_initial_state_unavailable") from exc
        if not isinstance(observed, GateState):
            raise GateActuatorError("gate_initial_state_invalid")
        # Adapter registration is not accepted until its initial read-back and
        # audit record have both succeeded.
        correlation_id = "gate-register-" + uuid4().hex
        self._audit("gate_adapter_registered", {
            "gate_id": spec.gate_id, "authority": spec.authority,
            "observed_state": observed.value, "safe_state": spec.safe_state.value,
            "correlation_id": correlation_id,
        }, "system:adapter-registration", correlation_id)
        self._specs[spec.gate_id] = spec
        self._actuators[spec.gate_id] = actuator
        self._locks[spec.gate_id] = threading.RLock()

    def expire_due_gates(self, *, now: datetime | None = None) -> list[dict]:
        """Close owner-approved OPEN states whose bounded expiry has elapsed.

        This method performs no scheduling by itself. A runtime worker must be
        explicitly enabled after actuator commissioning; tests may call it with
        a synthetic clock.
        """
        current = now or datetime.now().astimezone()
        if current.tzinfo is None:
            raise GateActuatorError("expiry_clock_timezone_required")
        results = []
        for gate_id, record in list(self._open_expiries.items()):
            lock = self._locks.get(gate_id)
            if lock is None:
                continue
            with lock:
                if self._open_expiries.get(gate_id) != record:
                    continue
                try:
                    expiry = datetime.fromisoformat(record["expires_at"].replace("Z", "+00:00"))
                    if expiry.tzinfo is None:
                        raise ValueError("expiry_timezone_missing")
                except (KeyError, TypeError, ValueError):
                    results.append({"gate_id": gate_id, "status": "HOLD",
                                    "error": "stored_expiry_invalid"})
                    continue
                if current.astimezone(expiry.tzinfo) < expiry:
                    continue
                spec = self._specs[gate_id]
                actuator = self._actuators[gate_id]
                try:
                    previous = actuator.get_state()
                    if previous != spec.safe_state:
                        actuator.set_state(
                            spec.safe_state, actor=record["actor"],
                            purpose="approved open period expired",
                            expires_at=None, approval_ref=record["approval_ref"],
                        )
                    actual = actuator.get_state()
                    if actual != spec.safe_state:
                        raise GateActuatorError("gate_expiry_safe_state_unverified")
                    correlation_id = "gate-expiry-" + uuid4().hex
                    self._audit("gate_open_expired_closed", {
                        "gate_id": gate_id,
                        "previous_state": previous.value if isinstance(previous, GateState) else "UNKNOWN",
                        "resulting_state": actual.value,
                        "safe_state": spec.safe_state.value,
                        "expired_at": expiry.isoformat(),
                        "approval_ref": record["approval_ref"],
                        "correlation_id": correlation_id,
                    }, record["actor"], correlation_id)
                    self._open_expiries.pop(gate_id, None)
                    results.append({"gate_id": gate_id, "status": "CLOSED_AND_VERIFIED",
                                    "state": actual.value})
                except Exception as exc:
                    try:
                        actual = actuator.get_state()
                    except Exception:
                        actual = None
                    results.append({
                        "gate_id": gate_id, "status": "HOLD",
                        "safe_state_verified": actual == spec.safe_state,
                        "error": type(exc).__name__,
                    })
        return results

    def inventory(self) -> list[dict]:
        return [{
            "gate_id": spec.gate_id,
            "authority": spec.authority,
            "supported_states": [state.value for state in spec.supported_states],
            "capability_class": spec.capability_class.value,
            "classification_evidence": spec.classification_evidence,
            "dependencies": list(spec.dependencies),
            "actuator_registered": spec.gate_id in self._actuators,
            "safe_state": spec.safe_state.value,
            "requires_exploration_window": spec.requires_exploration_window,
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
        if requested == GateState.OPEN and spec.requires_exploration_window:
            if not self._authorize_open_window(gate_id, approval_ref):
                raise GateActuatorError("outside_gate_exploration_window_not_open")
        if requested not in spec.supported_states:
            raise GateActuatorError("state_not_supported_by_owner_adapter")
        if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 180:
            raise GateActuatorError("approval_reference_required")
        if requested == GateState.OPEN:
            if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 500:
                raise GateActuatorError("bounded_open_purpose_required")
            if not isinstance(expires_at, str) or not expires_at.strip():
                raise GateActuatorError("open_expiry_required")
            try:
                expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            except ValueError:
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
            if not isinstance(previous, GateState):
                raise GateActuatorError("gate_state_readback_invalid")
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
            if requested == GateState.OPEN:
                self._open_expiries[gate_id] = {
                    "expires_at": expires_at, "actor": actor,
                    "approval_ref": approval_ref, "correlation_id": correlation_id,
                }
            else:
                self._open_expiries.pop(gate_id, None)
            return {
                "gate_id": gate_id, "state": actual.value,
                "previous_state": previous.value, "verified": True,
                "correlation_id": correlation_id,
            }
        except Exception as exc:
            try:
                actual_state = actuator.get_state()
            except Exception:
                actual_state = None
            # An audit/read-back failure after a transition is not success. Drive
            # the adapter to its declared safe state and verify that state.
            if actual_state != spec.safe_state:
                try:
                    actuator.set_state(
                        spec.safe_state, actor=actor,
                        purpose="fail-safe after unverified gate transition",
                        expires_at=None, approval_ref=approval_ref,
                    )
                    actual_state = actuator.get_state()
                except Exception:
                    actual_state = None
            actual = actual_state.value if isinstance(actual_state, GateState) else "UNKNOWN"
            if actual_state == spec.safe_state:
                self._open_expiries.pop(gate_id, None)
            try:
                self._audit("gate_state_failed", {
                    "gate_id": gate_id, "previous_state": previous.value if previous else "UNKNOWN",
                    "requested_state": requested.value, "actual_state": actual,
                    "safe_state": spec.safe_state.value,
                    "safe_state_verified": actual_state == spec.safe_state,
                    "error": type(exc).__name__, "correlation_id": correlation_id,
                }, actor, correlation_id)
            except Exception:
                pass
            if actual_state != spec.safe_state:
                raise GateActuatorError("gate_failure_safe_state_unverified") from exc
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


def _default_gate_audit(event: str, details: dict, actor: str, correlation_id: str) -> None:
    """Persist gate audit and verified state in the dedicated Clone gate store."""
    from datetime import datetime, timezone
    import clone_gate_state_store

    occurred_at = datetime.now(timezone.utc).isoformat()
    observed = None
    if event == "gate_adapter_registered":
        observed = details.get("observed_state")
    elif event == "gate_state_verified":
        observed = details.get("resulting_state")
    elif event == "gate_state_failed":
        observed = details.get("actual_state")
    gate_state = None
    if observed in {state.value for state in GateState}:
        gate_state = {
            "gate_id": details["gate_id"], "state": observed,
            "observed_at": occurred_at, "correlation_id": correlation_id,
        }
    clone_gate_state_store.persist_event({
        "event_id": str(uuid4()), "event": event, "actor": actor,
        "timestamp": occurred_at,
        "details": {**details, "correlation_id": correlation_id},
    }, gate_state)


def _default_registry() -> GateActuatorRegistry:
    global _registry
    if _registry is None:
        import owner_auth

        _registry = GateActuatorRegistry(
            authorize_owner=lambda actor: (
                isinstance(actor, str)
                and actor.strip().lower() in owner_auth.allowed_emails()
            ),
            audit=_default_gate_audit,
        )
    return _registry


def register_gate_actuator(spec: GateSpec, actuator: GateActuator) -> None:
    """Register a real owner-subsystem adapter after persisted/observed state reconciliation."""
    import clone_gate_state_store
    persisted = clone_gate_state_store.load_gate_states().get(spec.gate_id)
    observed = actuator.get_state()
    if not isinstance(observed, GateState):
        raise GateActuatorError("gate_initial_state_invalid")
    if persisted and persisted.get("state") != observed.value:
        raise GateActuatorError("persisted_gate_state_mismatch")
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
