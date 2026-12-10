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


    def test_pure_unit_environment_cannot_reach_database_or_matrix(self):
        env = build_test_environment({
            "PATH": "/usr/bin", "DATABASE_URL": "postgresql://local",
            "COMPLAINT_DATA_ENCRYPTION_KEY": "test-only-key",
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "RENDER_SERVICE_NAME": "clone-test",
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_maintenance",
            "GREENCO_CLONE_DATABASE_HOST": "localhost",
            "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL": "postgresql://matrix",
        }, database_enabled=False)
        self.assertEqual(env["PATH"], "/usr/bin")
        for key in ("DATABASE_URL", "RENDER_SERVICE_ID", "RENDER_SERVICE_NAME",
                    "COMPLAINT_DATA_ENCRYPTION_KEY", "GREENCO_CLONE_DB_ISOLATED",
                    "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL"):
            self.assertNotIn(key, env)

    def test_postgres_environment_keeps_ephemeral_identity_and_strips_matrix(self):
        env = build_test_environment({
            "PATH": "/usr/bin", "DATABASE_URL": "postgresql://localhost/greenco_maintenance",
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "RENDER_SERVICE_NAME": "clone-test",
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_maintenance",
            "GREENCO_CLONE_DATABASE_HOST": "localhost",
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
            "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL": "postgresql://matrix",
        }, database_enabled=True)
        self.assertEqual(env["DATABASE_URL"], "postgresql://localhost/greenco_maintenance")
        self.assertEqual(env["RENDER_SERVICE_ID"], "srv-dc9j8jou01pc73a9sa10")
        self.assertNotIn("RENDER_SERVICE_NAME", env)
        self.assertNotIn("GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL", env)


if __name__ == "__main__":
    unittest.main()
