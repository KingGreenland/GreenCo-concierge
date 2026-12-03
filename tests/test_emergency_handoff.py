import pathlib
import unittest

from health_safety import assess_reported_symptoms


ROOT = pathlib.Path(__file__).resolve().parents[1]


class EmergencyHandoffTests(unittest.TestCase):
    def test_emergency_result_links_to_device_handoff(self):
        result = assess_reported_symptoms("Person is unconscious")
        action = result["emergency_action"]
        self.assertTrue(action["required"])
        self.assertEqual(action["handoff_url"], "/emergency-call")
        self.assertEqual(action["handoff_mode"], "user_initiated_device_dialer")
        self.assertFalse(action["automated_calling_enabled"])
        self.assertFalse(action["automated_dispatch_enabled"])

    def test_handoff_page_uses_native_dialer_and_one_time_location(self):
        page = (ROOT / "emergency-call.html").read_text(encoding="utf-8")
        self.assertIn('href="tel:911"', page)
        self.assertIn("getCurrentPosition", page)
        self.assertIn("maximumAge:0", page)
        self.assertNotIn("fetch(", page)
        self.assertNotIn("XMLHttpRequest", page)
        self.assertIn("not sent to GreenCo", page)

    def test_non_emergency_does_not_require_call(self):
        result = assess_reported_symptoms("Mild seasonal sneezing")
        self.assertFalse(result["emergency_action"]["required"])


if __name__ == "__main__":
    unittest.main()
