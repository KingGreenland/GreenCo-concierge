import unittest
from unittest.mock import patch

import internal_test_result_ledger as ledger


class InternalTestResultLedgerTests(unittest.TestCase):
    def test_result_ledger_is_registered_in_internal_test_catalog(self):
        import internal_test_system
        component = next(
            row for row in internal_test_system.COMPONENTS
            if row["id"] == "internal_test_result_ledger"
        )
        self.assertEqual(component["module"], "internal_test_result_ledger.py")
        self.assertIn("static", component["safe_tests"])
        self.assertIn("synthetic", component["safe_tests"])
        self.assertEqual(component["protected_tests"], [])

    def test_failed_summary_sets_error_severity_even_without_result_rows(self):
        with patch("greenco_operational_log.record_event", return_value={
            "recorded": True, "durable": False,
        }) as record:
            ledger.record_test_run("agent_suite", {"status": "failed", "reports": []})
        self.assertEqual(record.call_args.kwargs["severity"], "error")

    def test_records_compact_hash_bound_result_index_to_operational_log(self):
        report = {
            "status": "failed",
            "summary": {"tests_run": 3, "passed": 2, "failed": 1},
            "results": [
                {"test_id": "test-a", "status": "passed", "detail": "not copied"},
                {"test_id": "test-b", "status": "failed", "detail": "private detail not copied"},
            ],
            "safety": {"project_code_executed": False, "deployment_performed": False},
        }
        event = {"recorded": True, "durable": True, "event_id": "event-1", "event_hash": "a" * 64}
        with patch("greenco_operational_log.record_event", return_value=event) as record:
            result = ledger.record_test_run("offline_suite", report, context={
                "commit_sha": "b" * 40,
                "service_id": "srv-dc9j8jou01pc73a9sa10",
                "profile": "offline_static_synthetic",
            })
        self.assertTrue(result["recorded"])
        self.assertTrue(result["durable"])
        self.assertEqual(result["persistence"], "postgresql_append_only")
        self.assertEqual(len(result["result_sha256"]), 64)
        metadata = record.call_args.kwargs["metadata"]
        self.assertEqual(metadata["summary"]["failed"], 1)
        self.assertFalse(metadata["independently_verified"])
        self.assertEqual(metadata["evidence_state"], "reported_not_independently_verified")
        self.assertEqual(metadata["result_status_counts"], {"passed": 1, "failed": 1})
        self.assertNotIn("private detail", str(metadata))
        self.assertEqual(record.call_args.args[1], "internal_test.run_recorded")

    def test_ephemeral_fallback_is_never_reported_as_durable(self):
        with patch("greenco_operational_log.record_event", return_value={
            "recorded": True, "durable": False, "event_id": "local-1",
        }):
            result = ledger.record_test_run("agent_suite", {
                "reports": [{"ai_id": "agent-a", "accepted": True, "failed": 0}],
            })
        self.assertTrue(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["persistence"], "local_ephemeral_hash_chained")

    def test_failed_log_write_is_reported_not_hidden(self):
        with patch("greenco_operational_log.record_event", side_effect=RuntimeError("private")):
            result = ledger.record_test_run("site_acceptance", {"accepted": False})
        self.assertFalse(result["recorded"])
        self.assertFalse(result["durable"])
        self.assertEqual(result["error_code"], "RuntimeError")

    def test_protected_diagnostics_failure_sets_error_severity(self):
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            ledger.record_test_run("protected_diagnostics", {"passed": False})
        self.assertEqual(record.call_args.kwargs["severity"], "error")

    def test_missing_safety_fields_remain_unknown_not_false(self):
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            ledger.record_test_run("agent_suite", {"status": "passed"})
        metadata = record.call_args.kwargs["metadata"]
        self.assertIsNone(metadata["execution_performed"])
        self.assertIsNone(metadata["deployment_performed"])

    def test_invalid_commit_hash_is_rejected(self):
        with self.assertRaises(ledger.TestResultLedgerError):
            ledger.record_test_run("offline_suite", {}, context={"commit_sha": "bad"})

    def test_unhashable_result_status_is_normalized_without_crashing(self):
        report = {"results": [
            {"test_id": "dict-status", "status": {"value": "passed"}},
            {"test_id": "list-status", "status": ["passed"]},
        ]}
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            result = ledger.record_test_run("offline_suite", report)
        self.assertTrue(result["recorded"])
        metadata = record.call_args.kwargs["metadata"]
        self.assertEqual(metadata["result_status_counts"], {"unknown": 2})
        self.assertEqual(record.call_args.kwargs["severity"], "error")

    def test_untrusted_summary_cannot_override_normalized_result_totals(self):
        report = {
            "status": "passed",
            "summary": {"tests_run": 1, "passed": 100, "failed": 0},
            "results": [{"test_id": "real-failure", "status": "failed"}],
        }
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            ledger.record_test_run("offline_suite", report)
        metadata = record.call_args.kwargs["metadata"]
        self.assertEqual(metadata["summary"]["passed"], 0)
        self.assertEqual(metadata["summary"]["failed"], 1)
        self.assertEqual(metadata["summary"]["tests_run"], 1)
        self.assertEqual(record.call_args.kwargs["severity"], "error")

    def test_execution_context_requires_and_records_valid_artifact_hash(self):
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            ledger.record_test_run("program_sandbox_execution", {"status": "passed"}, context={
                "artifact_sha256": "a" * 64,
                "approval_ref": "run-approval-001",
                "sandbox_id": "sbx-example",
                "exit_code": 0,
            })
        metadata = record.call_args.kwargs["metadata"]
        self.assertEqual(metadata["artifact_sha256"], "a" * 64)
        self.assertEqual(metadata["approval_ref"], "run-approval-001")
        self.assertEqual(metadata["sandbox_id"], "sbx-example")
        self.assertEqual(metadata["exit_code"], 0)

    def test_invalid_execution_artifact_hash_is_rejected(self):
        with self.assertRaises(ledger.TestResultLedgerError):
            ledger.record_test_run("program_sandbox_execution", {}, context={"artifact_sha256": "bad"})

    def test_blocked_execution_is_logged_as_warning_not_success(self):
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            ledger.record_test_run("program_sandbox_execution", {
                "status": "blocked",
                "results": [{"test_id": "sandbox_process_exit", "status": "blocked"}],
            })
        self.assertEqual(record.call_args.kwargs["severity"], "warning")

    def test_result_row_count_is_bounded(self):
        report = {"results": [{"test_id": f"test-{i}", "status": "passed"} for i in range(700)]}
        with patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": False}) as record:
            result = ledger.record_test_run("offline_suite", report)
        metadata = record.call_args.kwargs["metadata"]
        self.assertEqual(metadata["result_count"], 500)
        self.assertTrue(metadata["result_rows_truncated"])
        self.assertEqual(result["result_count"], 500)


if __name__ == "__main__":
    unittest.main()
