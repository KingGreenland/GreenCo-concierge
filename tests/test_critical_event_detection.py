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

    def test_stroke_sign_without_sudden_onset_not_classified_as_stroke(self):
        result = screen_critical_event({**BASE, "speech_difficulty": True})
        self.assertNotIn("possible_stroke", result["possible_event_categories"])
        self.assertEqual(result["screening_result"], "not_determined")

    def test_heart_attack_warning_sign_triggers_911(self):
        result = screen_critical_event({**BASE, "chest_discomfort": True})
        self.assertIn("possible_heart_attack", result["possible_event_categories"])

    def test_no_warning_sign_does_not_clear_person(self):
        result = screen_critical_event(BASE)
        self.assertIsNone(result["safe_to_wait"])
        self.assertEqual(result["screening_result"], "not_determined")
        self.assertIn("does not rule out", result["instruction"])

    def test_invalid_source_rejected(self):
        with self.assertRaises(ValueError):
            screen_critical_event({**BASE, "source": "guess"})

    def test_non_boolean_sensor_value_rejected(self):
        with self.assertRaises(ValueError):
            screen_critical_event({**BASE, "chest_discomfort": 1})


if __name__ == "__main__":
    unittest.main()
