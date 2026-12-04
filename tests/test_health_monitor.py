import unittest
from datetime import datetime, timezone, timedelta

import health_monitor


class HealthMonitorTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)

    def obs(self, value, hours_ago, metric="heart_rate", unit="bpm", source="test wearable"):
        return {
            "metric": metric, "unit": unit, "value": value, "source": source,
            "measured_at": (self.now - timedelta(hours=hours_ago)).isoformat(),
        }

    def test_requires_timezone_aware_timestamp(self):
        with self.assertRaises(ValueError):
            health_monitor.validate_observations([{
                "metric": "heart_rate", "unit": "bpm", "value": 70,
                "source": "watch", "measured_at": "2026-12-03T12:00:00",
            }])

    def test_rejects_unknown_metric_and_unit_mismatch(self):
        for metric, unit in [("unknown", "bpm"), ("heart_rate", "percent")]:
            with self.assertRaises(ValueError):
                health_monitor.validate_observations([{
                    "metric": metric, "unit": unit, "value": 70,
                    "source": "watch", "measured_at": self.now.isoformat(),
                }])

    def test_rejects_bool_and_non_finite_values(self):
        for value in [True, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                health_monitor.validate_observations([{
                    "metric": "heart_rate", "unit": "bpm", "value": value,
                    "source": "watch", "measured_at": self.now.isoformat(),
                }])

    def test_personal_baseline_requires_three_prior_samples(self):
        result = health_monitor.analyze_health_observations(
            [self.obs(60, 4), self.obs(62, 3), self.obs(61, 2), self.obs(70, 1)],
            now=self.now,
        )
        metric = result["metrics"][0]
        self.assertEqual(metric["personal_baseline_median"], 61)
        self.assertEqual(metric["difference_from_personal_baseline"], 9)
        self.assertEqual(metric["trend_interpretation"], "variation_from_personal_baseline_only")

    def test_marks_old_readings_stale(self):
        result = health_monitor.analyze_health_observations([self.obs(70, 30)], now=self.now)
        self.assertTrue(result["metrics"][0]["stale"])

    def test_never_returns_diagnosis_or_clinical_alerts(self):
        result = health_monitor.analyze_health_observations([self.obs(70, 1)], now=self.now)
        self.assertIsNone(result["diagnosis"])
        self.assertEqual(result["clinical_alerts"], [])

    def test_caps_payload_size(self):
        with self.assertRaises(ValueError):
            health_monitor.validate_observations([self.obs(70, 1)] * 501)


if __name__ == "__main__":
    unittest.main()
