import os
import unittest
from unittest.mock import patch

import greenco_system_monitor as monitor


class GreenCoSystemMonitorTests(unittest.TestCase):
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

    def test_invalid_port_is_not_probed(self):
        with patch.dict(os.environ, {"GREENCO_MONITOR_HOSTS": "example.invalid:70000"}, clear=True):
            with patch("greenco_system_monitor.socket.create_connection") as connect:
                result = monitor._network_checks()
        self.assertEqual(result["checks"][0]["state"], "invalid_port")
        connect.assert_not_called()

    def test_network_target_count_is_bounded_to_twelve(self):
        targets = ",".join("host%d.internal:443" % index for index in range(13))
        with patch.dict(os.environ, {"GREENCO_MONITOR_HOSTS": targets}, clear=True):
            with patch("greenco_system_monitor.socket.create_connection") as connect:
                connect.return_value.__enter__.return_value = None
                result = monitor._network_checks()
        self.assertEqual(len(result["checks"]), 12)
        self.assertEqual(connect.call_count, 12)
        self.assertTrue(all(call.kwargs.get("timeout") == 2.0 for call in connect.call_args_list))

    def test_monitor_interval_is_bounded_and_invalid_values_fall_back(self):
        for value, expected in (("1", 15), ("99999", 900), ("bad", monitor.DEFAULT_INTERVAL), ("60", 60)):
            with self.subTest(value=value), patch.dict(
                os.environ, {"GREENCO_SYSTEM_MONITOR_INTERVAL_SECONDS": value}, clear=True
            ):
                self.assertEqual(monitor._interval_seconds(), expected)

    def test_monitor_requires_clone_write_gate_before_start(self):
        with patch.dict(os.environ, {
            "GREENCO_SYSTEM_MONITOR_ENABLED": "true",
            "RENDER_SERVICE_ID": monitor.SERVICE_ID,
            "DATABASE_URL": "postgresql://configured",
        }, clear=True), patch.object(monitor.database, "database_writes_enabled", return_value=False), patch.object(
            monitor.threading, "Thread"
        ) as thread:
            result = monitor.start()
        self.assertFalse(result["started"])
        thread.assert_not_called()

    def test_monitor_does_not_start_on_non_clone_service(self):
        with patch.dict(os.environ, {
            "GREENCO_SYSTEM_MONITOR_ENABLED": "true",
            "RENDER_SERVICE_ID": "not-the-clone",
            "DATABASE_URL": "postgresql://configured",
        }, clear=True), patch.object(monitor.database, "database_writes_enabled", return_value=True), patch.object(
            monitor.threading, "Thread"
        ) as thread:
            result = monitor.start()
        self.assertFalse(result["started"])
        thread.assert_not_called()

    def test_monitor_start_is_singleton_and_can_be_stopped(self):
        import threading
        existing = unittest.mock.Mock()
        existing.is_alive.side_effect = [True, True, False]
        with patch.object(monitor, "_MONITOR_THREAD", existing), patch.object(
            monitor, "_MONITOR_STOP_EVENT", threading.Event()
        ), patch.dict(os.environ, {
            "GREENCO_SYSTEM_MONITOR_ENABLED": "true",
            "RENDER_SERVICE_ID": monitor.SERVICE_ID,
            "DATABASE_URL": "postgresql://configured",
        }, clear=True), patch.object(monitor.database, "database_writes_enabled", return_value=True):
            result = monitor.start()
            self.assertTrue(result["already_running"])
            self.assertTrue(monitor.stop()["stopped"])


if __name__ == "__main__":
    unittest.main()
