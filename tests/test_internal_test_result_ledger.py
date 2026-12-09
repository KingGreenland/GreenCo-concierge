import unittest
from unittest.mock import patch

import internal_test_result_ledger as ledger


class InternalTestResultLedgerTests(unittest.TestCase):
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

    def test_invalid_commit_hash_is_rejected(self):
        with self.assertRaises(ledger.TestResultLedgerError):
            ledger.record_test_run("offline_suite", {}, context={"commit_sha": "bad"})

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
