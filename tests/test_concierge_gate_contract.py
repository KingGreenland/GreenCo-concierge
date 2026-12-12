import unittest
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from concierge_gate_contract import (
    CapabilityClass, GateActuatorError, GateActuatorRegistry, GateSpec, GateState,
    classify_capability, evaluate_capability,
)


class FakeActuator:
    def __init__(self, initial=GateState.NORMAL_OPERATIONAL, mismatch=False):
        self.state = initial
        self.mismatch = mismatch
        self.calls = []

    def set_state(self, state, *, actor, purpose, expires_at, approval_ref):
        self.calls.append((state, actor, purpose, expires_at, approval_ref))
        self.state = GateState.CLOSED if self.mismatch else state

    def get_state(self):
        return self.state


class GateContractTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.actuator = FakeActuator()
        self.registry = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=lambda event, details, actor, correlation_id:
                self.events.append((event, details, actor, correlation_id)),
        )
        self.registry.register(
            GateSpec(
                gate_id="fixture_gate",
                authority="fixture_subsystem",
                capability_class=CapabilityClass.BASE,
                classification_evidence="test-fixture/source-and-dependency-review",
            ),
            self.actuator,
        )

    def test_registration_rejects_incomplete_or_malformed_actuators(self):
        class MissingReadback:
            def set_state(self, *args, **kwargs):
                pass

        with self.assertRaisesRegex(GateActuatorError, "gate_actuator_interface_incomplete"):
            self.registry.register(
                GateSpec(gate_id="missing_readback", authority="fixture"),
                MissingReadback(),
            )
        with self.assertRaisesRegex(GateActuatorError, "gate_identity_and_authority_required"):
            self.registry.register(
                GateSpec(gate_id="", authority="fixture"),
                FakeActuator(),
            )
        with self.assertRaisesRegex(GateActuatorError, "gate_dependencies_invalid"):
            self.registry.register(
                GateSpec(gate_id="bad_dependencies", authority="fixture",
                         dependencies=("valid", 42)),
                FakeActuator(),
            )

    def test_registration_rejects_partial_state_contract(self):
        with self.assertRaisesRegex(GateActuatorError, "all_three_gate_states_required"):
            self.registry.register(
                GateSpec(
                    gate_id="partial_gate", authority="fixture",
                    supported_states=(GateState.NORMAL_OPERATIONAL, GateState.CLOSED),
                ),
                FakeActuator(),
            )

    def test_each_of_three_states_is_dispatched_and_read_back(self):
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        for state in (GateState.NORMAL_OPERATIONAL, GateState.OPEN, GateState.CLOSED):
            result = self.registry.set_state(
                gate_id="fixture_gate", state=state.value,
                actor="owner@example.test",
                purpose="bounded test" if state == GateState.OPEN else "",
                expires_at=expiry if state == GateState.OPEN else None,
                approval_ref="approval-123",
            )
            self.assertTrue(result["verified"])
            self.assertEqual(result["state"], state.value)
        self.assertEqual(len(self.actuator.calls), 3)

    def test_open_rejects_non_string_expiry_without_leaking_type_error(self):
        for expiry in (None, 5, True, [], {}):
            with self.subTest(expiry=expiry):
                with self.assertRaisesRegex(GateActuatorError, "open_expiry_invalid"):
                    self.registry.set_state(
                        gate_id="fixture_gate", state="OPEN",
                        actor="owner@example.test", purpose="bounded test",
                        expires_at=expiry, approval_ref="approval-123",
                    )

    def test_open_requires_purpose_timezone_expiry_and_approval(self):
        with self.assertRaisesRegex(GateActuatorError, "bounded_open_purpose_required"):
            self.registry.set_state(
                gate_id="fixture_gate", state="OPEN", actor="owner@example.test",
                 expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(), approval_ref="a",
            )
        with self.assertRaisesRegex(GateActuatorError, "open_expiry_timezone_required"):
            self.registry.set_state(
                gate_id="fixture_gate", state="OPEN", actor="owner@example.test",
                purpose="test", expires_at="2030-01-01T00:00:00", approval_ref="a",
            )
        with self.assertRaisesRegex(GateActuatorError, "approval_reference_required"):
            self.registry.set_state(
                gate_id="fixture_gate", state="CLOSED", actor="owner@example.test",
            )

    def test_open_expiry_cannot_exceed_gate_specific_limit(self):
        with self.assertRaisesRegex(GateActuatorError, "open_expiry_exceeds_gate_limit"):
            self.registry.set_state(
                gate_id="fixture_gate", state="OPEN", actor="owner@example.test",
                purpose="bounded test",
                expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
                approval_ref="approval",
            )

    def test_non_owner_is_denied_before_actuator(self):
        with self.assertRaises(PermissionError):
            self.registry.set_state(
                gate_id="fixture_gate", state="CLOSED", actor="agent@example.test",
                approval_ref="a",
            )
        self.assertEqual(self.actuator.calls, [])

    def test_unknown_gate_and_unknown_state_fail_closed(self):
        with self.assertRaisesRegex(GateActuatorError, "gate_actuator_not_registered"):
            self.registry.set_state(
                gate_id="not_registered", state="CLOSED", actor="owner@example.test",
                approval_ref="a",
            )
        with self.assertRaisesRegex(GateActuatorError, "unknown_gate_state"):
            self.registry.set_state(
                gate_id="fixture_gate", state="FORCE_OPEN", actor="owner@example.test",
                approval_ref="a",
            )

    def test_readback_mismatch_is_not_reported_as_success(self):
        self.actuator.mismatch = True
        with self.assertRaisesRegex(GateActuatorError, "gate_state_readback_mismatch"):
            self.registry.set_state(
                gate_id="fixture_gate", state="OPEN", actor="owner@example.test",
                purpose="bounded test",
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                approval_ref="a",
            )
        self.assertTrue(any(event[0] == "gate_state_failed" for event in self.events))

    def test_failed_open_attempt_is_compensated_to_closed_and_verified(self):
        class OpensThenRaises(FakeActuator):
            def set_state(self, state, *, actor, purpose, expires_at, approval_ref):
                if state == GateState.OPEN:
                    self.state = GateState.OPEN
                    raise RuntimeError("simulated partial open")
                super().set_state(
                    state, actor=actor, purpose=purpose,
                    expires_at=expires_at, approval_ref=approval_ref,
                )

        actuator = OpensThenRaises()
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=lambda event, details, actor, correlation_id:
                self.events.append((event, details, actor, correlation_id)),
        )
        registry.register(
            GateSpec(gate_id="partial_open", authority="fixture"),
            actuator,
        )
        with self.assertRaisesRegex(GateActuatorError, "gate_actuation_failed"):
            registry.set_state(
                gate_id="partial_open", state="OPEN",
                actor="owner@example.test", purpose="bounded test",
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                approval_ref="approval-partial-open",
            )
        self.assertEqual(actuator.get_state(), GateState.CLOSED)
        self.assertTrue(any(event[0] == "gate_state_compensated_closed" for event in self.events))
        failed = [event for event in self.events if event[0] == "gate_state_failed"][-1]
        self.assertEqual(failed[1]["compensation"], "closed_and_verified")
        self.assertEqual(failed[1]["actual_state"], "CLOSED")

    def test_failed_open_compensation_is_audited_as_unresolved(self):
        class CannotCloseAfterPartialOpen(FakeActuator):
            def set_state(self, state, *, actor, purpose, expires_at, approval_ref):
                if state == GateState.OPEN:
                    self.state = GateState.OPEN
                    raise RuntimeError("simulated partial open")
                if state == GateState.CLOSED:
                    raise RuntimeError("simulated close failure")
                super().set_state(
                    state, actor=actor, purpose=purpose,
                    expires_at=expires_at, approval_ref=approval_ref,
                )

        actuator = CannotCloseAfterPartialOpen()
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=lambda event, details, actor, correlation_id:
                self.events.append((event, details, actor, correlation_id)),
        )
        registry.register(
            GateSpec(gate_id="unresolved_open", authority="fixture"),
            actuator,
        )
        with self.assertRaisesRegex(GateActuatorError, "gate_actuation_failed"):
            registry.set_state(
                gate_id="unresolved_open", state="OPEN",
                actor="owner@example.test", purpose="bounded test",
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                approval_ref="approval-unresolved-open",
            )
        self.assertEqual(actuator.get_state(), GateState.OPEN)
        self.assertTrue(any(event[0] == "gate_state_compensation_failed" for event in self.events))
        failed = [event for event in self.events if event[0] == "gate_state_failed"][-1]
        self.assertEqual(failed[1]["compensation"], "failed")
        self.assertEqual(failed[1]["actual_state"], "OPEN")

    def test_concurrent_state_changes_are_serialized_per_gate(self):
        class SlowActuator(FakeActuator):
            def __init__(self):
                super().__init__()
                self.guard = threading.Lock()
                self.active_calls = 0
                self.max_active_calls = 0

            def set_state(self, state, *, actor, purpose, expires_at, approval_ref):
                with self.guard:
                    self.active_calls += 1
                    self.max_active_calls = max(self.max_active_calls, self.active_calls)
                time.sleep(0.03)
                try:
                    super().set_state(
                        state, actor=actor, purpose=purpose,
                        expires_at=expires_at, approval_ref=approval_ref,
                    )
                finally:
                    with self.guard:
                        self.active_calls -= 1

        slow = SlowActuator()
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=lambda *args: None,
        )
        registry.register(
            GateSpec(gate_id="serialized", authority="fixture",
                     capability_class=CapabilityClass.BASE,
                     classification_evidence="concurrency-test"),
            slow,
        )

        def request(state):
            return registry.set_state(
                gate_id="serialized", state=state,
                actor="owner@example.test", approval_ref="approval",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(request, ("CLOSED", "NORMAL_OPERATIONAL")))
        self.assertTrue(all(item["verified"] for item in results))
        self.assertEqual(slow.max_active_calls, 1)

    def test_classification_requires_evidence_and_keeps_unknown_unclassified(self):
        with self.assertRaisesRegex(GateActuatorError, "classification_evidence_required"):
            classify_capability(capability_class="OPTIONAL", evidence_ref="")
        unknown = classify_capability(capability_class="UNCLASSIFIED", evidence_ref="")
        self.assertEqual(unknown["capability_class"], "UNCLASSIFIED")
        optional = classify_capability(
            capability_class="OPTIONAL", evidence_ref="dependency-review-42",
            dependencies=("base.identity", "security.audit"),
        )
        self.assertEqual(optional["dependencies"], ["base.identity", "security.audit"])

    def test_base_functionality_does_not_depend_on_paid_entitlement(self):
        result = evaluate_capability(
            capability_class="BASE", identity_verified=True, safety_passed=True,
            license_active=False, permission_granted=False, consent_granted=False,
        )
        self.assertTrue(result["allowed"])
        self.assertFalse(result["license_required"])

    def test_optional_capability_requires_all_separate_checks(self):
        denied = evaluate_capability(
            capability_class="OPTIONAL", identity_verified=True, safety_passed=True,
            license_active=True, permission_granted=True, consent_granted=False,
        )
        self.assertFalse(denied["allowed"])
        self.assertIn("consent_granted", denied["missing"])
        allowed = evaluate_capability(
            capability_class="OPTIONAL", identity_verified=True, safety_passed=True,
            license_active=True, permission_granted=True, consent_granted=True,
        )
        self.assertTrue(allowed["allowed"])

    def test_mandatory_security_cannot_be_disabled_by_missing_license(self):
        result = evaluate_capability(
            capability_class="MANDATORY_SECURITY", identity_verified=True,
            safety_passed=True, license_active=False,
        )
        self.assertTrue(result["required"])
        self.assertTrue(result["allowed"])
        self.assertFalse(result["license_required"])
        denied = evaluate_capability(
            capability_class="MANDATORY_SECURITY", identity_verified=True,
            safety_passed=False, license_active=True,
        )
        self.assertFalse(denied["allowed"])


if __name__ == "__main__":
    unittest.main()
