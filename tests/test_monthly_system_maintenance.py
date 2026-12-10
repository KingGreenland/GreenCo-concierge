import unittest

from scripts.monthly_system_maintenance import build_test_environment, summarize_test_output


class MonthlyMaintenanceOutputTests(unittest.TestCase):
    def test_summary_preserves_all_failure_and_error_identifiers(self):
        stdout = "test output\nFAIL: test_one (tests.test_one.Case)\n"
        stderr = (
            "ERROR: test_two (tests.test_two.Case)\n"
            "Ran 42 tests in 1.2s\n"
            "FAILED (failures=1, errors=1)\n"
        )
        result = summarize_test_output(stdout, stderr)
        self.assertEqual(len(result["failed_test_cases"]), 2)
        self.assertIn("test_one", result["failed_test_cases"][0])
        self.assertIn("test_two", result["failed_test_cases"][1])
        self.assertEqual(result["ran_summary"], "Ran 42 tests in 1.2s")
        self.assertEqual(result["result_summary"], "FAILED (failures=1, errors=1)")

    def test_successful_suite_has_no_failed_test_identifiers(self):
        result = summarize_test_output("", "Ran 7 tests in 0.2s\nOK\n")
        self.assertEqual(result["failed_test_cases"], [])
        self.assertEqual(result["result_summary"], "OK")


if __name__ == "__main__":
    unittest.main()
