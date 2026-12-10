import unittest
import uuid

import database
import greenco_operational_log as operational_log
import internal_test_result_ledger as ledger


@unittest.skipUnless(database.database_url(), "requires disposable PostgreSQL")
class InternalTestResultLedgerPostgresTests(unittest.TestCase):
    def test_agent_test_evidence_is_durable_and_hash_chain_verifies(self):
        system_id = "greenco-test-ledger-" + uuid.uuid4().hex[:12]
        report = {
            "status": "passed",
            "accepted": True,
            "summary": {"tests_run": 2},
            "results": [
                {"test_id": "language-volume-retrieval", "status": "passed"},
                {"test_id": "agent-evidence-redaction", "status": "passed"},
            ],
            "private_input": "must-not-be-copied-into-the-ledger",
        }
        recorded = ledger.record_test_run(
            "agent_offline_suite",
            report,
            context={"commit_sha": "a" * 40},
            system_id=system_id,
        )
        self.assertTrue(recorded["recorded"], recorded)
        self.assertTrue(recorded["durable"], recorded)
        self.assertEqual(recorded["persistence"], "postgresql_append_only")
        self.assertEqual(recorded["result_count"], 2)

        verification = operational_log.verify_chain(system_id, limit=10)
        self.assertTrue(verification["verified"], verification)
        self.assertEqual(verification["checked"], 1)
        events = operational_log.read_events(system_id, limit=10)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "internal_test.run_recorded")
        self.assertNotIn("must-not-be-copied-into-the-ledger", str(events[0]["metadata"]))
        self.assertEqual(events[0]["metadata"]["evidence_state"], "reported_not_independently_verified")


if __name__ == "__main__":
    unittest.main()
