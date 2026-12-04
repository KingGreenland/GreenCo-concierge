import unittest
from unittest.mock import patch

import health_program


class HealthProgramTests(unittest.TestCase):
    def test_requires_object_and_supported_section(self):
        with self.assertRaises(ValueError):
            health_program.run_health_program([])
        with self.assertRaises(ValueError):
            health_program.run_health_program({"unknown": True})

    def test_empty_request_rejected(self):
        with self.assertRaises(ValueError):
            health_program.run_health_program({})

    def test_critical_emergency_stops_routine_sections(self):
        payload = {
            "critical_event": {
                "source": "witness_report",
                "observed_at": "2026-12-03T12:00:00Z",
                "unresponsive": True,
                "absent_or_abnormal_breathing": True,
            },
            "evaluation": {"systems": {}},
            "observations": [{"bad": "data"}],
        }
        result = health_program.run_health_program(payload)
        self.assertEqual(result["status"], "emergency_warning_signs_detected")
        self.assertIn("evaluation", result["sections_skipped"])
        self.assertNotIn("trends", result["sections"])
        self.assertIsNone(result["diagnosis"])
        self.assertFalse(result["privacy"]["persisted"])

    def test_symptom_red_flag_stops_routine_sections(self):
        result = health_program.run_health_program({
            "symptoms": "I have severe chest pain",
            "observations": [{"bad": "data"}],
        })
        self.assertEqual(result["status"], "emergency_warning_signs_detected")
        self.assertNotIn("trends", result["sections"])

    def test_non_emergency_sections_are_combined(self):
        result = health_program.run_health_program({
            "evaluation": {"systems": {}},
            "observations": [{
                "metric": "heart_rate", "unit": "bpm", "value": 72,
                "source": "user_entry", "measured_at": "2026-12-03T12:00:00Z",
            }],
            "skin_observations": [{
                "features": {"surface": "dryness"},
                "source": "self_report",
                "observed_at": "2026-12-03T12:00:00Z",
            }],
            "sleep_events": [],
        })
        self.assertIn("evaluation", result["sections"])
        self.assertIn("trends", result["sections"])
        self.assertIn("context", result["sections"])
        self.assertIsNone(result["clinical_clearance"])
        self.assertFalse(result["privacy"]["sensor_accessed"])

    def test_no_automatic_persistence_or_sensor_access(self):
        result = health_program.run_health_program({"evaluation": {"systems": {}}})
        self.assertEqual(result["privacy"]["persisted"], False)
        self.assertEqual(result["privacy"]["sensor_accessed"], False)


if __name__ == "__main__":
    unittest.main()
