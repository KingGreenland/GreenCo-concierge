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
        self.assertIn('fetch("/api/member/me",{credentials:"same-origin"})', page)
        self.assertNotIn('fetch("/api/member/location', page)
        self.assertNotIn("XMLHttpRequest", page)
        self.assertIn("not sent to GreenCo", page)
        self.assertIn("saved address may not be your current location", page)

    def test_dispatcher_statement_is_honest_and_requests_no_delay(self):
        page = (ROOT / "emergency-call.html").read_text(encoding="utf-8")
        self.assertIn("Prepare dispatcher statement", page)
        self.assertIn("Please dispatch emergency services now", page)
        self.assertIn("do not delay dispatch", page)
        self.assertIn("state your name and that you are the authorized human caller", page)
        self.assertIn("incident or call reference number if one is available", page)
        self.assertIn("GreenCo has not placed a call", page)

    def test_location_is_inserted_into_dispatch_statement_fields(self):
        page = (ROOT / "emergency-call.html").read_text(encoding="utf-8")
        self.assertIn("document.getElementById('coords').value=coordinateText", page)
        self.assertIn("reported accuracy", page)
        self.assertIn("captured '+captured", page)
        self.assertIn("cannot infer those details from GPS coordinates", page)

    def test_non_emergency_does_not_require_call(self):
        result = assess_reported_symptoms("Mild seasonal sneezing")
        self.assertFalse(result["emergency_action"]["required"])


if __name__ == "__main__":
    unittest.main()
