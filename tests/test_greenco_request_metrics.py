import unittest

import greenco_request_metrics as metrics


class RequestMetricsTests(unittest.TestCase):
    def setUp(self):
        metrics.reset_for_tests()

    def test_snapshot_hides_latency_until_minimum_sample_count(self):
        for _ in range(4):
            metrics.record_request(100, 200)
        self.assertIsNone(metrics.snapshot()["p95_ms"])

    def test_snapshot_reports_latency_and_error_rate_without_urls_or_payloads(self):
        for _ in range(9):
            metrics.record_request(100, 200)
        metrics.record_request(900, 500)
        result = metrics.snapshot()
        self.assertEqual(result["request_count"], 10)
        self.assertEqual(result["p95_ms"], 900)
        self.assertEqual(result["error_rate"], 0.1)
        self.assertNotIn("url", result)
        self.assertNotIn("payload", result)


if __name__ == "__main__":
    unittest.main()
