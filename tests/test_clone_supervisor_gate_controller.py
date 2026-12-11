import unittest
from datetime import datetime, timezone, timedelta

from clone_supervisor_gate_controller import (
    CloneSupervisorGateController, GateControllerError,
    EXTERNAL_SOURCE_GATE, REQUIRED_PREFLIGHTS,
)


class FakeBackend:
    def __init__(self):
        self.owner = "founder"
        self.owner_allowed = True
        self.checks = {name: True for name in REQUIRED_PREFLIGHTS}
        self.external_closed = True
        self.internal_open = False
        self.windows = {}
        self.events = []
        self.snapshot = {"normal_mode": "enabled", "agent_mode": "regular"}
        self.fail_open = False
        self.fail_restore = False

    def authorize_owner(self, actor):
        return self.owner_allowed and actor == self.owner

    def authorize_recovery(self, actor):
        return actor == "clone-supervisor-recovery"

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
        self.internal_open = False

    def restore_regular_mode(self, *, snapshot, actor, window_id):
        if self.fail_restore:
            raise RuntimeError("simulated restore failure")
        self.snapshot = dict(snapshot)

    def force_close_external_source(self, *, actor, window_id, reason):
        self.external_closed = True

    def external_source_is_closed(self):
        return self.external_closed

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
        self.events.append((event, details))


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend()
        self.controller = CloneSupervisorGateController(self.backend)
        self.now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)

    def test_owner_authorization_is_backend_verified(self):
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(actor="agent", now=self.now)

    def test_one_internal_window_opens_and_restores_regular_mode(self):
        self.backend.snapshot = {"normal_mode": "enabled", "agent_mode": "regular"}
        window = self.controller.start_test_window(
            actor="founder", duration_minutes=10, now=self.now,
        )
        self.assertEqual(window["status"], "active")
        self.assertTrue(self.backend.internal_open)
        self.assertTrue(self.backend.external_closed)
        result = self.controller.end_test_window(
            actor="founder", window_id=window["window_id"],
            now=self.now + timedelta(minutes=2),
        )
        self.assertEqual(result["status"], "closed_and_restored")
        self.assertFalse(self.backend.internal_open)
        self.assertTrue(self.backend.external_closed)
        self.assertEqual(self.backend.snapshot, {"normal_mode": "enabled", "agent_mode": "regular"})

    def test_each_required_control_is_preflight_not_an_independent_gate(self):
        for name in REQUIRED_PREFLIGHTS:
            backend = FakeBackend()
            backend.checks[name] = False
            controller = CloneSupervisorGateController(backend)
            with self.assertRaises(GateControllerError):
                controller.start_test_window(actor="founder", now=self.now)
            self.assertFalse(backend.internal_open)
            self.assertTrue(backend.external_closed)

    def test_external_source_is_forced_closed_before_preflight(self):
        self.backend.external_closed = False
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.assertTrue(self.backend.external_closed)
        self.controller.end_test_window(
            actor="founder", window_id=window["window_id"],
            now=self.now + timedelta(minutes=1),
        )
        self.assertTrue(self.backend.external_closed)

    def test_open_failure_rolls_back_and_restores(self):
        self.backend.fail_open = True
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(actor="founder", now=self.now)
        self.assertFalse(self.backend.internal_open)
        self.assertTrue(self.backend.external_closed)

    def test_expired_window_recovers(self):
        window = self.controller.start_test_window(
            actor="founder", duration_minutes=1, now=self.now,
        )
        recovered = self.controller.recover_expired_windows(
            now=self.now + timedelta(minutes=2),
        )
        self.assertEqual(recovered[0]["window_id"], window["window_id"])
        self.assertFalse(self.backend.internal_open)
        self.assertTrue(self.backend.external_closed)

    def test_restore_failure_is_not_reported_as_success(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.backend.fail_restore = True
        with self.assertRaises(GateControllerError):
            self.controller.end_test_window(
                actor="founder", window_id=window["window_id"],
                now=self.now + timedelta(minutes=1),
            )
        self.assertEqual(self.backend.windows[window["window_id"]]["status"], "restore_failed")

    def test_window_requester_must_still_be_authorized_to_close(self):
        window = self.controller.start_test_window(actor="founder", now=self.now)
        self.backend.owner_allowed = False
        with self.assertRaises(GateControllerError):
            self.controller.end_test_window(
                actor="founder", window_id=window["window_id"],
                now=self.now + timedelta(minutes=1),
            )

    def test_window_duration_is_bounded(self):
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(
                actor="founder", duration_minutes=31, now=self.now,
            )

    def test_naive_datetime_is_rejected(self):
        with self.assertRaises(GateControllerError):
            self.controller.start_test_window(
                actor="founder", now=datetime(2026, 12, 11, 12, 0),
            )


if __name__ == "__main__":
    unittest.main()
