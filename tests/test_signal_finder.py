import unittest

from signal_finder import is_signal_request, interpret_signal_request


class SignalFinderTests(unittest.TestCase):
    def test_recognizes_home_device_requests(self):
        for message in (
            "Play a video on the living room TV",
            "Set an alarm for 6:30",
            "Check the house air quality",
            "Alert me if the security system activates",
            "Can you check the stove?",
        ):
            self.assertTrue(is_signal_request(message), message)

    def test_does_not_match_general_request(self):
        self.assertFalse(is_signal_request("Help me create a website"))

    def test_stove_remote_ignition_is_blocked(self):
        result = interpret_signal_request("Turn on the stove remotely")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["intent"], "stove_on")
        self.assertEqual(result["actions"], [])

    def test_stove_status_does_not_claim_connection(self):
        result = interpret_signal_request("Check if the oven is on")
        self.assertEqual(result["status"], "manual_safety_check")
        self.assertEqual(result["actions"], [])

    def test_security_disable_is_blocked(self):
        result = interpret_signal_request("Disable my home security alarm")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["intent"], "security_disable")

    def test_security_alert_requires_integration(self):
        result = interpret_signal_request("Alert me if my security system activates")
        self.assertEqual(result["status"], "alert_monitoring_request")
        self.assertIn("not connected", result["message"])

    def test_health_monitoring_disclaims_active_protection(self):
        result = interpret_signal_request("Monitor carbon monoxide and water leaks")
        self.assertEqual(result["status"], "monitoring_request")
        self.assertIn("not active monitoring", result["message"])

    def test_tv_and_alarm_are_proposals_not_commands(self):
        self.assertEqual(interpret_signal_request("Play a movie on the TV")["actions"], [])
        self.assertEqual(interpret_signal_request("Set an alarm for 7 AM")["actions"], [])

    def test_rejects_oversized_input(self):
        with self.assertRaises(ValueError):
            interpret_signal_request("x" * 1201)


if __name__ == "__main__":
    unittest.main()
