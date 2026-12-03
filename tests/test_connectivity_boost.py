import unittest
from datetime import datetime, timedelta, timezone

from connectivity_boost import BoostSettings, ConnectivityBoostController


class FakeAdapter:
    def __init__(self):
        self.state = {"power_saving": True, "profile": "normal"}
        self.restores = 0

    def capture_state(self):
        return dict(self.state)

    def apply_performance_preferences(self, settings):
        self.state = {"power_saving": not settings.disable_power_saving,
                      "profile": "performance"}

    def restore_state(self, snapshot):
        self.state = dict(snapshot)
        self.restores += 1


class ConnectivityBoostTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        self.adapter = FakeAdapter()
        self.controller = ConnectivityBoostController(
            self.adapter, clock=lambda: self.now
        )

    def test_start_applies_preferences_and_expiry_restores(self):
        session = self.controller.start("test-1", BoostSettings(duration_seconds=30))
        self.assertEqual(self.adapter.state["profile"], "performance")
        self.assertEqual(session.expires_at, self.now + timedelta(seconds=30))
        self.now += timedelta(seconds=31)
        self.assertIsNone(self.controller.refresh())
        self.assertEqual(self.adapter.state["profile"], "normal")
        self.assertEqual(self.adapter.restores, 1)

    def test_manual_stop_restores_original_state(self):
        self.controller.start("test-2")
        self.controller.stop()
        self.assertEqual(self.adapter.state["power_saving"], True)

    def test_restarting_boost_restores_previous_before_new_session(self):
        self.controller.start("first")
        self.controller.start("second")
        self.assertEqual(self.adapter.restores, 1)
        self.assertEqual(self.controller.session.session_id, "second")

    def test_invalid_duration_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.start("bad", BoostSettings(duration_seconds=99999))

    def test_failed_adapter_apply_restores_snapshot(self):
        class BrokenAdapter(FakeAdapter):
            def apply_performance_preferences(self, settings):
                self.state["profile"] = "partially-changed"
                raise RuntimeError("driver failed")
        adapter = BrokenAdapter()
        controller = ConnectivityBoostController(adapter, clock=lambda: self.now)
        with self.assertRaises(RuntimeError):
            controller.start("failed")
        self.assertEqual(adapter.state["profile"], "normal")


if __name__ == "__main__":
    unittest.main()
