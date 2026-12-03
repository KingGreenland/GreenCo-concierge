import unittest

from connectivity_suggestions import build_connectivity_recommendations


class ConnectivitySuggestionTests(unittest.TestCase):
    def test_opt_in_is_required(self):
        with self.assertRaises(PermissionError):
            build_connectivity_recommendations({"links": []}, suggestions_enabled=False)

    def test_weak_link_suggests_timed_boost_without_radio_power_claim(self):
        result = build_connectivity_recommendations({
            "links": [{
                "transport": "wifi", "authorized": True, "enabled": True,
                "signal_dbm": -105, "latency_ms": 700, "packet_loss_pct": 8,
            }]
        }, suggestions_enabled=True)
        self.assertEqual(result["preference_patch"], {"boost_duration_seconds": 300})
        self.assertTrue(result["requires_member_approval"])
        self.assertFalse(result["enables_peer_upload_sharing"])
        self.assertIn("cannot increase certified radio output", result["suggestions"][0]["reason"])

    def test_multiple_authorized_links_suggest_multi_link(self):
        result = build_connectivity_recommendations({
            "links": [
                {"transport": "wifi", "authorized": True, "enabled": True, "signal_dbm": -65},
                {"transport": "cellular", "authorized": True, "enabled": True, "signal_dbm": -75},
            ]
        }, suggestions_enabled=True)
        self.assertTrue(result["preference_patch"]["multi_link_enabled"])

    def test_large_update_suggests_relay_discovery_not_upload_consent(self):
        result = build_connectivity_recommendations({
            "links": [{"transport": "wifi", "authorized": True, "enabled": True}],
            "large_update_pending": True,
        }, suggestions_enabled=True)
        self.assertTrue(result["preference_patch"]["relay_discovery_enabled"])
        self.assertNotIn("relay_upload_opt_in", result["preference_patch"])
        self.assertFalse(result["enables_peer_upload_sharing"])

    def test_unauthorized_link_rejected(self):
        with self.assertRaises(PermissionError):
            build_connectivity_recommendations({
                "links": [{"transport": "wifi", "authorized": False, "enabled": True}]
            }, suggestions_enabled=True)

    def test_invalid_observations_rejected(self):
        with self.assertRaises(ValueError):
            build_connectivity_recommendations({"links": []}, suggestions_enabled=True)
        with self.assertRaises(ValueError):
            build_connectivity_recommendations({
                "links": [{"transport": "wifi", "authorized": True, "enabled": True,
                           "signal_dbm": -999}]
            }, suggestions_enabled=True)


if __name__ == "__main__":
    unittest.main()
