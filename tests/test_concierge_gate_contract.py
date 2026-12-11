import unittest
from unittest.mock import patch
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

    def test_due_open_expiry_closes_and_verifies_safe_state(self):
        now = datetime.now(timezone.utc)
        expiry = now + timedelta(minutes=5)
        result = self.registry.set_state(
            gate_id="fixture_gate", state="OPEN", actor="owner@example.test",
            purpose="bounded test", expires_at=expiry.isoformat(),
            approval_ref="approval-expiry",
        )
        self.assertTrue(result["verified"])
        closed = self.registry.expire_due_gates(now=expiry + timedelta(seconds=1))
        self.assertEqual(closed, [{
            "gate_id": "fixture_gate", "status": "CLOSED_AND_VERIFIED", "state": "CLOSED",
        }])
        self.assertEqual(self.actuator.state, GateState.CLOSED)
        self.assertNotIn("fixture_gate", self.registry._open_expiries)
        self.assertIn("gate_open_expired_closed", [event[0] for event in self.events])

    def test_expiry_audit_failure_keeps_retry_record(self):
        fail_audit = {"enabled": True}
        events = []
        def audit(event, details, actor, correlation_id):
            events.append(event)
            if event == "gate_open_expired_closed" and fail_audit["enabled"]:
                raise RuntimeError("audit temporarily unavailable")
        actuator = FakeActuator()
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=audit,
        )
        registry.register(GateSpec(gate_id="retry-expiry", authority="fixture"), actuator)
        now = datetime.now(timezone.utc)
        expiry = now + timedelta(minutes=5)
        registry.set_state(
            gate_id="retry-expiry", state="OPEN", actor="owner@example.test",
            purpose="bounded test", expires_at=expiry.isoformat(),
            approval_ref="approval-retry",
        )
        first = registry.expire_due_gates(now=expiry + timedelta(seconds=1))
        self.assertEqual(first[0]["status"], "HOLD")
        self.assertEqual(actuator.state, GateState.CLOSED)
        self.assertIn("retry-expiry", registry._open_expiries)
        fail_audit["enabled"] = False
        second = registry.expire_due_gates(now=expiry + timedelta(seconds=2))
        self.assertEqual(second[0]["status"], "CLOSED_AND_VERIFIED")
        self.assertNotIn("retry-expiry", registry._open_expiries)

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

    def test_outside_access_gate_cannot_register_without_exploration_window_policy(self):
        with self.assertRaisesRegex(GateActuatorError, "outside_gate_requires_exploration_window_policy"):
            self.registry.register(
                GateSpec(gate_id="OUTSIDE-ACCESS-CONTROL", authority="site-controller"),
                FakeActuator(),
            )

    def test_outside_gate_does_not_query_window_authority_for_invalid_approval(self):
        window = unittest.mock.Mock(return_value=True)
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: True,
            audit=lambda *args: None,
            authorize_open_window=window,
        )
        registry.register(
            GateSpec(gate_id="OUTSIDE-ACCESS-CONTROL", authority="site-controller",
                     requires_exploration_window=True),
            FakeActuator(initial=GateState.CLOSED),
        )
        with self.assertRaisesRegex(GateActuatorError, "approval_reference_required"):
            registry.set_state(
                gate_id="OUTSIDE-ACCESS-CONTROL", state="OPEN", actor="owner",
                purpose="final exploration",
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                approval_ref=" " * 181,
            )
        window.assert_not_called()

    def test_outside_access_gate_requires_closed_safe_state_and_bounded_duration(self):
        with self.assertRaisesRegex(GateActuatorError, "outside_gate_safe_state_must_be_closed"):
            self.registry.register(
                GateSpec(gate_id="OUTSIDE-ACCESS-CONTROL", authority="site-controller",
                         requires_exploration_window=True, safe_state=GateState.OPEN),
                FakeActuator(),
            )
        with self.assertRaisesRegex(GateActuatorError, "outside_gate_open_duration_limit_exceeded"):
            self.registry.register(
                GateSpec(gate_id="OUTSIDE-ACCESS-CONTROL", authority="site-controller",
                         requires_exploration_window=True, max_open_seconds=3600),
                FakeActuator(),
            )

    def test_outside_access_gate_open_requires_independent_exploration_window(self):
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        actuator = FakeActuator(initial=GateState.CLOSED)
        denied = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=lambda *args: None,
        )
        denied.register(
            GateSpec(gate_id="OUTSIDE-ACCESS-CONTROL", authority="site-controller",
                     requires_exploration_window=True),
            actuator,
        )
        with self.assertRaisesRegex(GateActuatorError, "outside_gate_exploration_window_not_open"):
            denied.set_state(
                gate_id="OUTSIDE-ACCESS-CONTROL", state="OPEN",
                actor="owner@example.test", purpose="final route exploration",
                expires_at=expiry, approval_ref="window-approval",
            )
        self.assertEqual(actuator.state, GateState.CLOSED)

        approved = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=lambda *args: None,
            authorize_open_window=lambda gate_id, approval_ref: (
                gate_id == "OUTSIDE-ACCESS-CONTROL" and approval_ref == "window-approval"
            ),
        )
        approved.register(
            GateSpec(gate_id="OUTSIDE-ACCESS-CONTROL", authority="site-controller",
                     requires_exploration_window=True),
            actuator,
        )
        result = approved.set_state(
            gate_id="OUTSIDE-ACCESS-CONTROL", state="OPEN",
            actor="owner@example.test", purpose="final route exploration",
            expires_at=expiry, approval_ref="window-approval",
        )
        self.assertTrue(result["verified"])

    def test_audit_failure_after_open_forces_declared_safe_state(self):
        events = []
        def audit(event, details, actor, correlation_id):
            events.append(event)
            if event == "gate_state_verified":
                raise RuntimeError("audit store unavailable")
        actuator = FakeActuator(initial=GateState.CLOSED)
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: actor == "owner@example.test",
            audit=audit,
        )
        registry.register(
            GateSpec(gate_id="audit-gated", authority="fixture",
                     safe_state=GateState.CLOSED),
            actuator,
        )
        with self.assertRaisesRegex(GateActuatorError, "gate_actuation_failed"):
            registry.set_state(
                gate_id="audit-gated", state="OPEN", actor="owner@example.test",
                purpose="bounded test",
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                approval_ref="approval",
            )
        self.assertEqual(actuator.state, GateState.CLOSED)
        self.assertIn("gate_state_failed", events)
        self.assertEqual(actuator.calls[-1][0], GateState.CLOSED)

    def test_registration_requires_initial_state_audit(self):
        events = []
        def audit(event, details, actor, correlation_id):
            events.append(event)
            if event == "gate_adapter_registered":
                raise RuntimeError("audit unavailable")
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: True, audit=audit,
        )
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            registry.register(GateSpec(gate_id="audit-required", authority="fixture"), FakeActuator())
        self.assertEqual(registry.inventory(), [])

    def test_default_gate_audit_persists_verified_state_in_dedicated_store(self):
        import concierge_gate_contract as contract
        with patch("clone_gate_state_store.persist_event") as persist:
            contract._default_gate_audit(
                "gate_state_verified",
                {"gate_id": "GATE-0001", "resulting_state": "CLOSED"},
                "owner@example.test", "gate-correlation-1",
            )
        persist.assert_called_once()
        event, state = persist.call_args.args
        self.assertEqual(event["event"], "gate_state_verified")
        self.assertEqual(event["actor"], "owner@example.test")
        self.assertEqual(state["gate_id"], "GATE-0001")
        self.assertEqual(state["state"], "CLOSED")

    def test_gate_adapter_registration_reconciles_persisted_state(self):
        import concierge_gate_contract as contract
        registry = GateActuatorRegistry(
            authorize_owner=lambda actor: True, audit=lambda *args: None,
        )
        with patch("clone_gate_state_store.load_gate_states", return_value={
            "GATE-0001": {"state": "CLOSED"}
        }), patch.object(contract, "_default_registry", return_value=registry):
            contract.register_gate_actuator(
                GateSpec(gate_id="GATE-0001", authority="fixture"),
                FakeActuator(initial=GateState.CLOSED),
            )
        self.assertTrue(any(item["gate_id"] == "GATE-0001" for item in registry.inventory()))

        registry2 = GateActuatorRegistry(
            authorize_owner=lambda actor: True, audit=lambda *args: None,
        )
        with patch("clone_gate_state_store.load_gate_states", return_value={
            "GATE-0001": {"state": "OPEN"}
        }), patch.object(contract, "_default_registry", return_value=registry2):
            with self.assertRaisesRegex(GateActuatorError, "persisted_gate_state_mismatch"):
                contract.register_gate_actuator(
                    GateSpec(gate_id="GATE-0001", authority="fixture"),
                    FakeActuator(initial=GateState.CLOSED),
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
