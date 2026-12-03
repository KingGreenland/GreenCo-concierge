import unittest

import concierge_evolution


class ConnectivityPreferenceTests(unittest.TestCase):
    def test_connectivity_suggestions_are_disabled_by_default(self):
        settings = concierge_evolution.personalization_settings({})
        self.assertFalse(settings["connectivity_suggestions_enabled"])

    def test_connectivity_preferences_validate(self):
        result = concierge_evolution.validate_preferences({
            "connectivity": {
                "boost_duration_seconds": 300,
                "multi_link_enabled": True,
                "relay_discovery_enabled": True,
                "relay_upload_opt_in": False,
                "relay_upload_limit_mbps": 2.5,
                "allow_metered": False,
            },
            "personalization": {"connectivity_suggestions_enabled": True},
        })
        self.assertEqual(result["connectivity"]["boost_duration_seconds"], 300)
        self.assertTrue(result["personalization"]["connectivity_suggestions_enabled"])

    def test_connectivity_numeric_limits_are_enforced(self):
        for value in (14, 1801):
            with self.assertRaises(ValueError):
                concierge_evolution.validate_preferences({
                    "connectivity": {"boost_duration_seconds": value}
                })
        with self.assertRaises(ValueError):
            concierge_evolution.validate_preferences({
                "connectivity": {"relay_upload_limit_mbps": 0}
            })

    def test_connectivity_consent_flags_must_be_boolean(self):
        with self.assertRaises(ValueError):
            concierge_evolution.validate_preferences({
                "connectivity": {"relay_upload_opt_in": "yes"}
            })


if __name__ == "__main__":
    unittest.main()
