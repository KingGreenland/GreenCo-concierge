import unittest
from datetime import datetime, timezone, timedelta

from clone_supervisor_gate_controller import CloneSupervisorGateController, GateControllerError, REQUIRED_PREFLIGHTS


class FakeBackend:
    def __init__(self):
        self.owner = "founder"
        self.owner_allowed = True
        self.recovery_allowed = True
        self.checks = {name: True for name in REQUIRED_PREFLIGHTS}
        self.librarian_open = True
        self.internal_open = False
        self.windows = {}
        self.events = []
        self.snapshot = {"normal_mode": "enabled", "agent_mode": "regular"}
        self.fail_open = False
        self.fail_restore = False
        self.fail_close = False
        self.fail_audit_event = None

    def authorize_owner(self, actor):
        return self.owner_allowed and actor == self.owner

    def authorize_recovery(self, actor):
        return self.recovery_allowed and actor == "clone-supervisor-recovery"

    def reserve_window(self, window):
        if self.get_active_windows():
            return False
        self.windows[window["window_id"]] = dict(window)
        return True

    def preflight_test_window(self, actor):
        return dict(self.checks)

    def snapshot_regular_mode(self):
        return dict(self.snapshot)

    def open_internal_test_window(self, *, actor, window_id, expires_at):
        if self.fail_open:
            raise RuntimeError("simulated open failure")
        self.internal_open = True

    def close_internal_test_window(self, *, actor, window_id, reason):
        if self.fail_close:
            raise RuntimeError("simulated close failure")
        self.internal_open = False

    def restore_regular_mode(self, *, snapshot, actor, window_id):
        if self.fail_restore:
            raise RuntimeError("simulated restore failure")
        self.snapshot = dict(snapshot)

    def librarian_gate_is_open(self):
        return self.librarian_open

    def librarian_gate_is_closed(self):
        return not self.librarian_open

    def internal_test_window_is_open(self):
        return self.internal_open

    def save_window(self, window):
        self.windows[window["window_id"]] = dict(window)

    def get_active_windows(self):
        return [w for w in self.windows.values()
                if w["status"] in {"opening", "active", "rollback_incomplete", "restore_failed"}]

    def finish_window(self, window_id, *, status, finished_at):
        self.windows[window_id]["status"] = status
        self.windows[window_id]["finished_at"] = finished_at

    def audit(self, event, details):
        if event == self.fail_audit_event:
            raise RuntimeError("simulated audit failure")
        self.events.append((event, details))


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend()
        self.controller = CloneSupervisorGateController(self.backend)
        self.now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)

    def test_owner_authorization_is_backend_verified(self):
        with self.assertRaisesRegex(GateControllerError, "owner_authorization_required"):
            self.controller.start_test_window(actor="agent", now=self.now)

    def test_internal_window_opens_only_after_librarian_gate_is_open(self):
        self.backend.librarian_open = False
        with self.assertRaisesRegex(GateControllerError, "librarian_gate_must_be_open"):
            self.controller.start_test_window(actor="founder", now=self.now)
        self.assertFalse(self.backend.internal_open)

    def test_owner_closes_librarian_gate_before_supervisor_restores_mode(self):
        window = self.controller.start_test_window(actor="founder", duration_minutes=10, now=self.now)
        self.assertEqual(window["status"], "active")
        self.assertTrue(self.backend.internal_open)
        self.backend.librarian_open = False  # explicit owner actuator action, simulated
        result = self.controller.end_test_window(
            actor="founder", window_id=window["window_id"], now=self.now + timedelta(minutes=2),
        )
        self.assertEqual(result["status"], "closed_and_restored")
        self.assertEqual(result["librarian_gate"], "closed")
        self.assertFalse(self.backend.internal_open)

    def test_supervisor_refuses_to_restore_while_librarian_gate_is_open(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        with self.assertRaisesRegex(GateControllerError, "librarian_gate_must_be_closed_by_owner_first"):
            self.controller.end_test_window(
                actor="founder", window_id=window["window_id"], now=self.now + timedelta(minutes=1),
            )
        self.assertTrue(self.backend.internal_open)
        self.assertEqual(self.backend.windows[window["window_id"]]["status"], "active")

    def test_each_required_control_is_preflight_not_an_independent_gate(self):
        for name in REQUIRED_PREFLIGHTS:
            backend = FakeBackend()
            backend.checks[name] = False
            controller = CloneSupervisorGateController(backend)
            with self.assertRaisesRegex(GateControllerError, "test_window_preflight_failed"):
                controller.start_test_window(actor="founder", now=self.now)
            self.assertFalse(backend.internal_open)
            self.assertTrue(backend.librarian_open)

    def test_audit_failure_finalizes_reserved_window_before_any_actuator_opens(self):
        self.backend.fail_audit_event = "test_window_requested"
        with self.assertRaisesRegex(GateControllerError, "test_window_audit_unavailable"):
            self.controller.start_test_window(actor="founder", now=self.now)
        self.assertFalse(self.backend.internal_open)
        windows = list(self.backend.windows.values())
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0]["status"], "failed_closed")
        self.assertEqual(self.backend.get_active_windows(), [])

    def test_open_failure_never_changes_librarian_gate(self):
        self.backend.fail_open = True
        with self.assertRaisesRegex(GateControllerError, "test_window_open_failed_closed"):
            self.controller.start_test_window(actor="founder", now=self.now)
        self.assertFalse(self.backend.internal_open)
        self.assertTrue(self.backend.librarian_open)
        self.assertIn("librarian_gate_requires_owner_close",
                      self.backend.windows[next(iter(self.backend.windows))]["rollback_errors"])

    def test_expiry_recovery_waits_for_owner_gate_close(self):
        window = self.controller.start_test_window(
            actor="founder", duration_minutes=1, now=self.now,
        )
        recovered = self.controller.recover_expired_windows(now=self.now + timedelta(minutes=2))
        self.assertEqual(recovered, [])
        self.assertTrue(self.backend.internal_open)
        self.backend.librarian_open = False
        recovered = self.controller.recover_expired_windows(now=self.now + timedelta(minutes=3))
        self.assertEqual(recovered[0]["window_id"], window["window_id"])
        self.assertFalse(self.backend.internal_open)

    def test_restore_failure_is_not_reported_as_success(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.backend.librarian_open = False
        self.backend.fail_restore = True
        with self.assertRaisesRegex(GateControllerError, "test_window_restore_incomplete"):
            self.controller.end_test_window(
                actor="founder", window_id=window["window_id"], now=self.now + timedelta(minutes=1),
            )
        self.assertEqual(self.backend.windows[window["window_id"]]["status"], "restore_failed")

    def test_close_requires_owner_or_separately_authorized_recovery(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.backend.owner_allowed = False
        self.backend.recovery_allowed = False
        self.backend.librarian_open = False
        with self.assertRaisesRegex(GateControllerError, "owner_or_recovery_authorization_required"):
            self.controller.end_test_window(
                actor="founder", window_id=window["window_id"], now=self.now + timedelta(minutes=1),
            )

    def test_recovery_identity_cannot_close_a_window_before_expiry(self):
        window = self.controller.start_test_window(
            actor="founder", duration_minutes=10, now=self.now,
        )
        self.backend.owner_allowed = False
        self.backend.librarian_open = False
        with self.assertRaisesRegex(GateControllerError, "recovery_not_permitted_before_expiry"):
            self.controller.end_test_window(
                actor="clone-supervisor-recovery", window_id=window["window_id"],
                now=self.now + timedelta(minutes=2),
            )
        self.assertTrue(self.backend.internal_open)
        self.assertEqual(self.backend.windows[window["window_id"]]["status"], "active")

        result = self.controller.end_test_window(
            actor="clone-supervisor-recovery", window_id=window["window_id"],
            now=self.now + timedelta(minutes=11), reason="automatic_expiry_recovery",
        )
        self.assertEqual(result["status"], "closed_and_restored")
        self.assertFalse(self.backend.internal_open)

    def test_window_duration_is_bounded(self):
        with self.assertRaisesRegex(GateControllerError, "test_window_must_be_1_to_30_minutes"):
            self.controller.start_test_window(actor="founder", duration_minutes=31, now=self.now)

    def test_window_duration_rejects_boolean_and_fractional_values(self):
        for invalid in (True, False, 1.5, "5"):
            with self.subTest(duration_minutes=invalid):
                with self.assertRaisesRegex(GateControllerError, "test_window_must_be_1_to_30_minutes"):
                    self.controller.start_test_window(
                        actor="founder", duration_minutes=invalid, now=self.now,
                    )

    def test_expiry_recovery_rejects_missing_or_non_string_expiry(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.backend.windows[window["window_id"]]["expires_at"] = None
        recovered = self.controller.recover_expired_windows(now=self.now + timedelta(hours=1))
        self.assertEqual(recovered, [])
        self.assertTrue(self.backend.internal_open)
        self.assertTrue(any(event[0] == "test_window_recovery_blocked" for event in self.backend.events))

    def test_naive_datetime_is_rejected(self):
        with self.assertRaisesRegex(GateControllerError, "timezone_aware_time_required"):
            self.controller.start_test_window(actor="founder", now=datetime(2026, 12, 11, 12, 0))

    def test_close_failure_keeps_internal_gate_open_and_marks_recovery_incomplete(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.backend.librarian_open = False
        self.backend.fail_close = True
        with self.assertRaisesRegex(GateControllerError, "test_window_restore_incomplete"):
            self.controller.end_test_window(
                actor="founder", window_id=window["window_id"],
                now=self.now + timedelta(minutes=1),
            )
        self.assertTrue(self.backend.internal_open)
        self.assertEqual(
            self.backend.windows[window["window_id"]]["status"], "restore_failed"
        )


if __name__ == "__main__":
    unittest.main()
