import unittest
from unittest.mock import patch

import greenco_ai_self_reporting as reporting


class AISelfReportingFailureThrottleTests(unittest.TestCase):
    def setUp(self):
        reporting._REPORT_FAILURE_LAST_LOGGED.clear()

    def tearDown(self):
        reporting._REPORT_FAILURE_LAST_LOGGED.clear()

    def test_repeated_registry_failures_are_rate_limited_per_ai_and_error(self):
        registration = {
            "ai_id": "test-ai",
            "name": "Test AI",
            "role": "Test role",
            "working_as": "Test activity",
            "domain": "testing",
            "capabilities": [],
        }

        @reporting.track_activity(
            "test-ai",
            registration=registration,
            working_as="Test activity",
            location="tests",
        )
        def do_work():
            return "completed"

        with (
            patch.object(reporting, "report_activity", side_effect=RuntimeError("private connection detail")),
            patch.object(reporting, "_safe_report_error_code", return_value="database_url_missing"),
            patch.object(reporting.time, "monotonic", side_effect=[100.0, 101.0, 400.0, 401.0]),
            patch("builtins.print") as output,
        ):
            self.assertEqual(do_work(), "completed")
            self.assertEqual(do_work(), "completed")

        self.assertEqual(output.call_count, 2)
        for call in output.call_args_list:
            message = call.args[0]
            self.assertIn("database_url_missing", message)
            self.assertNotIn("private connection detail", message)

    def test_successful_report_clears_failure_throttle_for_ai(self):
        reporting._REPORT_FAILURE_LAST_LOGGED[("test-ai", "database_url_missing")] = 100.0
        reporting._clear_report_failure("test-ai")
        self.assertNotIn(("test-ai", "database_url_missing"), reporting._REPORT_FAILURE_LAST_LOGGED)


if __name__ == "__main__":
    unittest.main()
