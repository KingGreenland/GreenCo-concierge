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

    def test_failure_report_is_persisted_with_test_run(self):
        report = {
            "status": "failed", "suite": "offline_static_synthetic",
            "summary": {"tests_run": 2, "passed": 1, "failed": 1},
            "tests": [
                {"test_id": "contract.one", "status": "passed"},
                {"test_id": "contract.two", "status": "failed"},
            ],
            "safety": {"network_accessed": False},
        }
        with (
            patch.object(scheduler.internal_test_system, "run_offline_suite", return_value=report),
            patch("internal_test_ledger.record_test_run", return_value={"run_id": "failed-run"}) as record,
        ):
            result = scheduler.run_scheduled_suite(".")
        self.assertEqual(result["status"], "failed")
        details = record.call_args.kwargs["details"]
        self.assertEqual(details["failure_report"]["failed_test_ids"], ["contract.two"])
        self.assertEqual(details["failure_report"]["automatic_retest"], "scheduled_once")

    def test_failed_suite_gets_one_automatic_retest(self):
        with patch.object(scheduler, "run_scheduled_suite", side_effect=[
            {"status": "failed", "ledger_status": "persisted"},
            {"status": "passed", "ledger_status": "persisted"},
        ]) as run:
            result = scheduler.run_with_single_retest(".")
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["attempt_count"], 2)
        self.assertTrue(result["initial_failure_preserved"])
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args_list[1].kwargs["actor_id"], "greenco-test-retest")

    def test_inconclusive_suite_is_not_retried_as_if_it_were_a_test_failure(self):
        with patch.object(scheduler, "run_scheduled_suite", return_value={
            "status": "inconclusive", "ledger_status": "unavailable",
        }) as run:
            result = scheduler.run_with_single_retest(".")
        self.assertEqual(result["attempt_count"], 1)
        run.assert_called_once()

    def test_capacity_smoke_is_owner_gated_and_logged_without_schema_initialization(self):
        with (
            patch("internal_test_capacity.run_local_capacity_smoke", return_value={
                "status": "passed", "requests_sent": 5, "external_network": False,
            }) as probe,
            patch("internal_test_ledger.record_test_run", return_value={"run_id": "capacity-run"}) as record,
        ):
            result = scheduler.run_capacity_smoke(
                owner_approved=True, service_id="srv-dc9j8jou01pc73a9sa10", port=10000,
            )
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["ledger_status"], "persisted")
        self.assertEqual(probe.call_args.kwargs["service_id"], "srv-dc9j8jou01pc73a9sa10")
        self.assertFalse(record.call_args.kwargs["initialize_schema"])

    def test_read_only_database_result_is_logged_without_schema_initialization(self):
        with (
            patch("internal_test_database.run_read_only_acceptance", return_value={
                "status": "passed", "writes_performed": False, "ddl_performed": False,
            }),
            patch("internal_test_ledger.record_test_run", return_value={"run_id": "db-run"}) as record,
        ):
            result = scheduler.run_database_read_only_acceptance(
                owner_approved=True, service_id="srv-dc9j8jou01pc73a9sa10",
            )
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["ledger_status"], "persisted")
        self.assertFalse(record.call_args.kwargs["initialize_schema"])

    def test_network_probe_requires_clone_identity_and_explicit_allowlists(self):
        with (
            patch.dict("os.environ", {
                "GREENCO_INTERNAL_TEST_TARGETS": "matrix.internal",
                "GREENCO_INTERNAL_TEST_PORTS": "5432",
            }),
            patch("internal_test_network.probe_explicit_target", return_value={
                "status": "blocked", "reason": "owner_and_clone_gates_required",
                "network_probe_performed": False,
            }) as probe,
            patch("internal_test_ledger.record_test_run", return_value={"run_id": "run-2"}),
        ):
            result = scheduler.run_network_probe(
                "matrix.internal", 5432, owner_approved=True,
                service_id="wrong-service", service_name="greenco-concierge-evolution-test",
            )
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(probe.call_args.kwargs["environment_verified"])
        self.assertEqual(probe.call_args.kwargs["allowed_targets"], ["matrix.internal"])
        self.assertEqual(probe.call_args.kwargs["allowed_ports"], [5432])
        self.assertEqual(result["ledger_status"], "persisted")

    def test_scheduler_startup_contract_is_offline_only(self):
        source = open(scheduler.__file__, encoding="utf-8").read()
        self.assertIn('"static", "synthetic"', source)
        self.assertIn('network_accessed": False', source)
        self.assertIn('matrix_changed": False', source)


if __name__ == "__main__":
    unittest.main()
