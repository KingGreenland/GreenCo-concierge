import unittest
from member_emergency_profile import build_dispatcher_details, validate_emergency_profile


class MemberEmergencyProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "full_name": "Alex Example", "street_address": "10 Main Street",
            "unit": "Apt 2", "floor": "2", "entrance": "rear entrance",
            "callback_number": "+1 555 555 0100",
        }

    def test_requires_verified_member_subject_and_consent(self):
        with self.assertRaises(ValueError):
            validate_emergency_profile(self.profile, member_subject="", consented=True)
        with self.assertRaises(PermissionError):
            validate_emergency_profile(self.profile, member_subject="auth-subject-1", consented=False)

    def test_dispatch_details_are_member_scoped_and_separate_location_types(self):
        result = build_dispatcher_details(
            self.profile, member_subject="auth-subject-1", consented=True,
            device_location={"latitude": 40.5, "longitude": -78.4, "accuracy_m": 12, "captured_at": "2026-12-03T14:00:00Z"},
        )
        self.assertEqual(result["person_name"], "Alex Example")
        self.assertIn("Apt 2", result["saved_profile_address"])
        self.assertFalse(result["saved_address_is_device_location"])
        self.assertFalse(result["fresh_device_location"]["verified_street_address"])
        self.assertFalse(result["call_placed"])

    def test_emergency_profile_rejects_hidden_controls(self):
        bad = dict(self.profile, full_name="Alex\x00Example")
        with self.assertRaises(ValueError):
            validate_emergency_profile(bad, member_subject="auth-subject-1", consented=True)

    def test_device_location_requires_timezone_aware_iso_timestamp(self):
        for captured in ("now", "2026-12-03T14:00:00"):
            with self.subTest(captured=captured):
                with self.assertRaises(ValueError):
                    build_dispatcher_details(
                        self.profile, member_subject="auth-subject-1", consented=True,
                        device_location={
                            "latitude": 40.5, "longitude": -78.4, "accuracy_m": 12,
                            "captured_at": captured,
                        },
                    )

    def test_missing_device_location_is_not_fabricated(self):
        result = build_dispatcher_details(self.profile, member_subject="auth-subject-2", consented=True)
        self.assertIsNone(result["fresh_device_location"])

    def test_rejects_invalid_coordinates_and_phone(self):
        with self.assertRaises(ValueError):
            build_dispatcher_details(self.profile, member_subject="auth-subject-1", consented=True,
                device_location={"latitude": 999, "longitude": 0, "accuracy_m": 2, "captured_at": "now"})
        bad = dict(self.profile, callback_number="call me")
        with self.assertRaises(ValueError):
            validate_emergency_profile(bad, member_subject="auth-subject-1", consented=True)


if __name__ == "__main__":
    unittest.main()
