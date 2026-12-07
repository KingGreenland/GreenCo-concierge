import os
import unittest
from unittest.mock import patch

import greenco_system_monitor as monitor


class GreenCoSystemMonitorTests(unittest.TestCase):
    def test_monitor_start_is_platform_independent_and_feature_gated(self):
        class FakeThread:
            def __init__(self, **kwargs):
                self.kwargs = kwargs
                self.started = False
            def start(self):
                self.started = True

        with patch.dict(os.environ, {"GREENCO_SYSTEM_MONITOR_ENABLED": "true"}, clear=True):
            with (
                patch.object(monitor.database, "database_url", return_value="postgresql://configured"),
                patch.object(monitor.database, "ping", return_value=True),
                patch.object(monitor.threading, "Thread", FakeThread),
            ):
                with patch.object(monitor.operational_log, "record_startup") as record_startup:
                    result = monitor.start()
                self.assertTrue(result["started"])
                self.assertEqual(monitor.service_id(), "greenco-local")
                record_startup.assert_called_once()

    def test_monitor_does_not_start_without_explicit_flag(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(monitor.database, "database_url", return_value="postgresql://configured"):
                self.assertEqual(monitor.start(), {"started": False, "reason": "feature_flag_disabled"})

    def test_monitor_uses_explicit_green_co_instance_identity(self):
        with patch.dict(os.environ, {"GREENCO_INSTANCE_ID": "internal-recovery-test"}, clear=True):
            self.assertEqual(monitor.service_id(), "internal-recovery-test")

    def test_no_network_probe_without_explicit_targets(self):
        with patch.dict(os.environ, {}, clear=True):
            result = monitor._network_checks()
        self.assertFalse(result["configured"])
        self.assertEqual(result["checks"], [])

    def test_network_targets_are_explicit_and_bounded(self):
        with patch.dict(os.environ, {"GREENCO_MONITOR_HOSTS": "example.invalid:443"}, clear=True):
            with patch("greenco_system_monitor.socket.create_connection") as connect:
                connect.side_effect = OSError("test")
                result = monitor._network_checks()
        self.assertTrue(result["configured"])
        self.assertEqual(len(result["checks"]), 1)
        self.assertEqual(result["checks"][0]["state"], "unreachable")
        connect.assert_called_once()

    def test_invalid_target_is_not_probed(self):
        with patch.dict(os.environ, {"GREENCO_MONITOR_HOSTS": "bad-target"}, clear=True):
            with patch("greenco_system_monitor.socket.create_connection") as connect:
                result = monitor._network_checks()
        self.assertEqual(result["checks"][0]["state"], "invalid_configuration")
        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
