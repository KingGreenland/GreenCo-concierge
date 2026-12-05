import unittest
from datetime import datetime, timezone
import health_context

class HealthContextTests(unittest.TestCase):
    def test_skin_features_are_structured_and_counted(self):
        result = health_context.analyze_context_observations(
            skin_observations=[{
                "observed_at": "2026-12-03T08:00:00Z",
                "features": {"color_change": "paler", "surface": "dryness", "location": "hands"},
                "source": "self_report", "change_from_personal_baseline": True,
            }]
        )
        self.assertEqual(result["skin_observations"]["count"], 1)
        self.assertEqual(result["skin_observations"]["personal_baseline_changes_reported"], 1)
        self.assertFalse(result["causal_relationships_established"])

    def test_rejects_unrecognized_or_sensitive_inference_fields(self):
        with self.assertRaises(ValueError):
            health_context.analyze_context_observations(skin_observations=[{
                "observed_at": "2026-12-03T08:00:00Z",
                "features": {"race": "unknown"}, "source": "self_report",
            }])

    def test_pairs_sleep_start_and_wake(self):
        result = health_context.analyze_context_observations(sleep_events=[
            {"event": "sleep_start", "at": "2026-12-02T22:00:00-05:00"},
            {"event": "wake", "at": "2026-12-03T06:30:00-05:00"},
        ])
        self.assertEqual(result["sleep"]["completed_sessions"][0]["duration_minutes"], 510)

    def test_unpaired_sleep_event_is_not_fabricated(self):
        result = health_context.analyze_context_observations(sleep_events=[
            {"event": "sleep_start", "at": "2026-12-02T22:00:00Z"},
        ])
        self.assertEqual(result["sleep"]["completed_session_count"], 0)
        self.assertEqual(result["sleep"]["unpaired_events"], 1)

    def test_requires_timezone_and_valid_source(self):
        with self.assertRaises(ValueError):
            health_context.analyze_context_observations(skin_observations=[{
                "observed_at": "2026-12-03T08:00:00",
                "features": {"surface": "rash"}, "source": "self_report",
            }])

if __name__ == "__main__":
    unittest.main()
