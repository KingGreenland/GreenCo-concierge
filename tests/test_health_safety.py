import unittest

from health_safety import (
    assess_reported_symptoms, create_health_education_video_brief,
    detect_emergency_red_flags, health_monitoring_consent,
)


class HealthSafetyTests(unittest.TestCase):
    def test_chest_pain_routes_to_emergency_guidance(self):
        result = assess_reported_symptoms("I have severe chest pain and sweating")
        self.assertEqual(result["urgency"], "emergency_now")
        self.assertIsNone(result["diagnosis"])
        self.assertIn("Call 911", result["guidance"])

    def test_stroke_red_flags_route_to_emergency_guidance(self):
        result = assess_reported_symptoms("My speech is slurred and one side is weak")
        self.assertEqual(result["urgency"], "emergency_now")

    def test_negative_phrase_does_not_match_that_phrase(self):
        self.assertEqual(detect_emergency_red_flags("I have no chest pain"), [])

    def test_no_match_is_not_a_clearance(self):
        result = assess_reported_symptoms("I have a mild headache")
        self.assertEqual(result["urgency"], "not_determined")
        self.assertTrue(any("does not rule out" in item for item in result["limitations"]))

    def test_monitoring_requires_explicit_opt_in(self):
        result = health_monitoring_consent(
            explicit_opt_in=False, background_opt_in=True
        )
        self.assertFalse(result["monitoring_enabled"])
        self.assertFalse(result["background_monitoring_enabled"])
        self.assertFalse(result["native_health_api_connected"])

    def test_emergency_never_waits_for_video(self):
        result = create_health_education_video_brief("emergency_now", "stroke warning signs")
        self.assertFalse(result["created"])

    def test_education_video_is_not_an_ad(self):
        result = create_health_education_video_brief("routine_education", "sleep hygiene")
        self.assertFalse(result["commercial_ad"])
        self.assertFalse(result["personal_health_data_used_for_ad_targeting"])
        self.assertFalse(result["publish_without_clinical_review"])

    def test_empty_symptom_report_rejected(self):
        with self.assertRaises(ValueError):
            assess_reported_symptoms("   ")


    def test_emergency_response_marks_call_not_placed_and_requests_location(self):
        result = assess_reported_symptoms(
            "Person is unconscious and not breathing",
            emergency_location={"latitude": 40.5, "longitude": -78.4,
                                "accuracy_m": 15, "captured_at": "2026-12-03T10:00:00-05:00"},
        )
        action = result["emergency_action"]
        self.assertTrue(action["required"])
        self.assertEqual(action["call_number"], "911")
        self.assertEqual(action["call_status"], "not_placed_by_server")
        self.assertEqual(action["dispatch_status"], "not_contacted")
        self.assertEqual(action["location_status"], "device_location_supplied_unverified")

    def test_no_emergency_does_not_create_call_action(self):
        result = assess_reported_symptoms("Mild seasonal sneezing")
        self.assertFalse(result["emergency_action"]["required"])

    def test_bad_location_is_not_represented_as_verified(self):
        result = assess_reported_symptoms(
            "I have chest pain",
            emergency_location={"latitude": 900, "longitude": -78.4,
                                "accuracy_m": 5, "captured_at": "now"},
        )
        self.assertEqual(result["emergency_action"]["location_status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
