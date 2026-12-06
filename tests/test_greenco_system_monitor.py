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


if __name__ == "__main__":
    unittest.main()
