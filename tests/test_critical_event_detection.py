import unittest
from critical_event_detection import screen_critical_event


BASE = {"source": "witness_report", "observed_at": "2026-12-03T12:00:00Z"}


class CriticalEventScreenTests(unittest.TestCase):
    def test_cardiac_arrest_warning_signs_trigger_911(self):
        result = screen_critical_event({**BASE, "unresponsive": True, "absent_or_abnormal_breathing": True})
        self.assertEqual(result["screening_result"], "call_911_now")
        self.assertIn("possible_cardiac_arrest", result["possible_event_categories"])
        self.assertFalse(result["autonomous_dispatch_enabled"])
        self.assertEqual(result["call_status"], "not_placed_by_server")

    def test_sudden_be_fast_sign_triggers_911(self):
        result = screen_critical_event({**BASE, "onset_sudden": True, "speech_difficulty": True})
        self.assertIn("possible_stroke", result["possible_event_categories"])

    def test_stroke_sign_with_unknown_onset_routes_to_emergency(self):
        result = screen_critical_event({**BASE, "speech_difficulty": True})
        self.assertIn("possible_stroke", result["possible_event_categories"])
        self.assertEqual(result["screening_result"], "call_911_now")
        self.assertIn("onset_sudden", result["unknown_observations"])

    def test_heart_attack_warning_sign_triggers_911(self):
        result = screen_critical_event({**BASE, "chest_discomfort": True})
        self.assertIn("possible_heart_attack", result["possible_event_categories"])

    def test_no_warning_sign_does_not_clear_person(self):
        result = screen_critical_event(BASE)
        self.assertIsNone(result["safe_to_wait"])
        self.assertEqual(result["screening_result"], "not_determined")
        self.assertIn("does not rule out", result["instruction"])

    def test_omitted_observations_remain_unknown(self):
        result = screen_critical_event(BASE)
        self.assertEqual(result["input_completeness"], "partial_or_unknown")
        self.assertIn("chest_discomfort", result["unknown_observations"])

    def test_explicit_negative_observations_are_complete(self):
        payload = {**BASE, **{field: False for field in (
            "chest_discomfort", "upper_body_discomfort", "shortness_of_breath",
            "cold_sweat", "nausea", "lightheadedness", "sudden_balance_loss",
            "sudden_vision_change", "face_drooping", "one_sided_arm_weakness",
            "speech_difficulty", "sudden_confusion", "unresponsive",
            "absent_or_abnormal_breathing", "onset_sudden",
        )}}
        result = screen_critical_event(payload)
        self.assertEqual(result["input_completeness"], "all_fields_reported")
        self.assertEqual(result["unknown_observations"], [])

    def test_missing_stroke_onset_remains_unknown(self):
        result = screen_critical_event({**BASE, "speech_difficulty": True})
        self.assertIn("onset_sudden", result["unknown_observations"])
        self.assertEqual(result["input_completeness"], "partial_or_unknown")

    def test_timestamp_must_be_timezone_aware_iso8601(self):
        with self.assertRaises(ValueError):
            screen_critical_event({**BASE, "observed_at": "not-a-date"})
        with self.assertRaises(ValueError):
            screen_critical_event({**BASE, "observed_at": "2026-12-03T12:00:00"})

    def test_invalid_source_rejected(self):
        with self.assertRaises(ValueError):
            screen_critical_event({**BASE, "source": "guess"})

    def test_non_boolean_sensor_value_rejected(self):
        with self.assertRaises(ValueError):
            screen_critical_event({**BASE, "chest_discomfort": 1})


if __name__ == "__main__":
    unittest.main()
