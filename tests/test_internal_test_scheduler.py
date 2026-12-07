import unittest
from unittest.mock import patch

import internal_test_scheduler as scheduler


class InternalTestSchedulerTests(unittest.TestCase):
    def test_interval_is_bounded(self):
        with self.assertRaises(ValueError):
            scheduler.start_background_scheduler(".", interval_seconds=10)
        with self.assertRaises(ValueError):
            scheduler.start_background_scheduler(".", interval_seconds=90000)

    def test_scheduled_suite_persists_run_and_reports_ledger_evidence(self):
        source = {
            "status": "passed", "suite": "offline_static_and_synthetic",
            "summary": {"tests_run": 5, "passed": 5, "failed": 0},
        }
        record = {"run_id": "run-1", "id": 12}
        with (
            patch.object(scheduler.internal_test_system, "run_offline_suite", return_value=dict(source)),
            patch("internal_test_ledger.record_test_run", return_value=record),
        ):
            result = scheduler.run_scheduled_suite(".")
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["ledger_status"], "persisted")
        self.assertEqual(result["ledger"], record)

    def test_scheduled_suite_fails_closed_when_ledger_is_unavailable(self):
        source = {
            "status": "passed", "suite": "offline_static_and_synthetic",
            "summary": {"tests_run": 5, "passed": 5, "failed": 0},
        }
        with (
            patch.object(scheduler.internal_test_system, "run_offline_suite", return_value=dict(source)),
            patch("internal_test_ledger.record_test_run", side_effect=RuntimeError("database unavailable")),
        ):
            result = scheduler.run_scheduled_suite(".")
        self.assertEqual(result["status"], "inconclusive")
        self.assertEqual(result["ledger_status"], "unavailable")
        self.assertEqual(result["ledger_error_type"], "RuntimeError")

    def test_scheduler_startup_contract_is_offline_only(self):
        source = open(scheduler.__file__, encoding="utf-8").read()
        self.assertIn('"static", "synthetic"', source)
        self.assertIn('network_accessed": False', source)
        self.assertIn('matrix_changed": False', source)


if __name__ == "__main__":
    unittest.main()
