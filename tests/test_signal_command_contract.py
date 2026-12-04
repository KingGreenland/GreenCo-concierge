import unittest

from signal_command_contract import build_command_proposal


class SignalCommandContractTests(unittest.TestCase):
    def test_tv_request_becomes_non_executing_typed_proposal(self):
        result = build_command_proposal(
            "Play a video on the living room TV",
            {"intent": "tv_media_playback", "requires_confirmation": True, "status": "media_request"},
        )
        self.assertEqual(result["device_type"], "tv_media")
        self.assertEqual(result["operation"], "play_media")
        self.assertEqual(result["target_hint"], "living room")
        self.assertEqual(result["execution"], "not_enabled")
        self.assertEqual(result["authorization"], "not_checked")
        self.assertIsNone(result["result_receipt"])

    def test_alarm_time_is_extracted_without_scheduling(self):
        result = build_command_proposal(
            "Set an alarm for 6:30 AM",
            {"intent": "alarm_or_timer", "requires_confirmation": True, "status": "alarm_request"},
        )
        self.assertEqual(result["schedule_hint"], "6:30 AM")
        self.assertEqual(result["execution"], "not_enabled")

    def test_stove_ignition_is_blocked(self):
        result = build_command_proposal(
            "Turn on the stove remotely",
            {"intent": "stove_on", "requires_confirmation": False, "status": "blocked"},
        )
        self.assertEqual(result["policy"], "blocked")
        self.assertFalse(result["permitted_by_schema"])

    def test_security_disarm_is_blocked(self):
        result = build_command_proposal(
            "Disable the security system",
            {"intent": "security_disable", "requires_confirmation": False, "status": "blocked"},
        )
        self.assertEqual(result["policy"], "blocked")
        self.assertFalse(result["permitted_by_schema"])

    def test_home_sensor_proposal_does_not_claim_monitoring(self):
        result = build_command_proposal(
            "Monitor air quality and water leaks",
            {"intent": "home_sensor_monitoring", "requires_confirmation": True, "status": "monitoring_request"},
        )
        self.assertEqual(result["device_type"], "home_sensor")
        self.assertEqual(result["execution"], "not_enabled")
        self.assertEqual(result["capability_check"], "not_performed")

    def test_input_is_bounded(self):
        with self.assertRaises(ValueError):
            build_command_proposal("x" * 1201, {})


if __name__ == "__main__":
    unittest.main()
