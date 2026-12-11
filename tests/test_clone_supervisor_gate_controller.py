import unittest
from datetime import datetime, timezone, timedelta

from clone_supervisor_gate_controller import (
    CloneSupervisorGateController, GateControllerError, GateSpec,
    EXTERNAL_SOURCE_GATE,
)


class FakeBackend:
    def __init__(self):
        self.specs = [
            GateSpec("auth_gate", required_controls=("owner_auth", "session_binding")),
            GateSpec("database_isolation_gate", required_controls=("clone_identity", "db_attestation")),
            GateSpec("matrix_read_gate", required_controls=("read_scope", "tenant_isolation")),
            GateSpec("agent_permission_gate", required_controls=("role_check", "least_privilege")),
            GateSpec("audit_gate", required_controls=("append_only_audit", "event_integrity")),
            GateSpec(EXTERNAL_SOURCE_GATE, protected_external_source=True,
                     required_controls=("external_source_deny",)),
        ]
        self.states = {s.gate_id: "closed" for s in self.specs}
        self.windows = {}
        self.events = []
        self.fail_open = None

    def list_gates(self): return self.specs
    def get_gate_state(self, gate_id): return self.states[gate_id]
    def open_gate(self, gate_id, *, actor, purpose, window_id):
        if gate_id == EXTERNAL_SOURCE_GATE:
            raise AssertionError("external source gate must never open")
        if gate_id == self.fail_open:
            raise RuntimeError("gate readiness check failed")
        self.states[gate_id] = "open"
        self.events.append(("open", gate_id, purpose))
    def close_gate(self, gate_id, *, actor, reason, window_id):
        self.states[gate_id] = "closed"
        self.events.append(("close", gate_id, reason))
    def save_window(self, window): self.windows[window["window_id"]] = dict(window)
    def get_active_windows(self):
        return [w for w in self.windows.values() if w["status"] in {"opening", "active", "rollback_incomplete", "restore_failed"}]
    def finish_window(self, window_id, *, status, finished_at):
        self.windows[window_id]["status"] = status
        self.windows[window_id]["finished_at"] = finished_at
    def audit(self, event, details): self.events.append(("audit", event, details))


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend()
        self.controller = CloneSupervisorGateController(self.backend)
        self.now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)

    def test_owner_only(self):
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(actor="agent", owner_authorized=False, now=self.now)

    def test_all_guarded_gates_open_external_stays_closed_then_restore(self):
        window = self.controller.start_test_window(
            actor="clone-owner", owner_authorized=True, duration_minutes=10, now=self.now,
        )
        self.assertEqual(window["status"], "active")
        for gate in self.backend.specs:
            expected = "closed" if gate.gate_id == EXTERNAL_SOURCE_GATE else "open"
            self.assertEqual(self.backend.states[gate.gate_id], expected)
        result = self.controller.end_test_window(
            actor="clone-owner", window_id=window["window_id"], now=self.now + timedelta(minutes=2),
        )
        self.assertEqual(result["status"], "closed_and_restored")
        self.assertTrue(all(state == "closed" for state in self.backend.states.values()))

    def test_previously_open_gate_restored(self):
        self.backend.states["auth_gate"] = "open"
        window = self.controller.start_test_window(
            actor="clone-owner", owner_authorized=True, now=self.now,
        )
        self.controller.end_test_window(
            actor="clone-owner", window_id=window["window_id"], now=self.now + timedelta(minutes=1),
        )
        self.assertEqual(self.backend.states["auth_gate"], "open")

    def test_gate_precondition_failure_rolls_back(self):
        self.backend.fail_open = "matrix_read_gate"
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(
                actor="clone-owner", owner_authorized=True, now=self.now,
            )
        self.assertTrue(all(state == "closed" for state in self.backend.states.values()))

    def test_expired_window_recovers_and_closes(self):
        window = self.controller.start_test_window(
            actor="clone-owner", owner_authorized=True, duration_minutes=1, now=self.now,
        )
        result = self.controller.recover_expired_windows(now=self.now + timedelta(minutes=2))
        self.assertEqual(result[0]["window_id"], window["window_id"])
        self.assertTrue(all(state == "closed" for state in self.backend.states.values()))

    def test_external_gate_is_forced_closed_even_if_previously_open(self):
        self.backend.states[EXTERNAL_SOURCE_GATE] = "open"
        window = self.controller.start_test_window(
            actor="clone-owner", owner_authorized=True, now=self.now,
        )
        self.assertEqual(self.backend.states[EXTERNAL_SOURCE_GATE], "closed")
        self.controller.end_test_window(
            actor="clone-owner", window_id=window["window_id"], now=self.now + timedelta(minutes=1),
        )
        self.assertEqual(self.backend.states[EXTERNAL_SOURCE_GATE], "closed")

    def test_non_clone_gate_registry_is_rejected(self):
        self.backend.specs[0] = GateSpec(
            "auth_gate", scope="master", required_controls=("owner_auth",),
        )
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(
                actor="clone-owner", owner_authorized=True, now=self.now,
            )

    def test_window_duration_is_bounded(self):
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(
                actor="clone-owner", owner_authorized=True, duration_minutes=31, now=self.now,
            )


if __name__ == "__main__":
    unittest.main()
