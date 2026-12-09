"""Disposable-PostgreSQL lifecycle tests for the Librarian-controlled Connection Checker store."""
import unittest
import uuid

import connection_checker_store as checker
import database


class ConnectionCheckerPostgresLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This suite is run only by the GitHub Actions disposable PostgreSQL service.
        if not database.database_url():
            raise unittest.SkipTest("requires disposable PostgreSQL")
        with database.connection() as conn:
            for statement in checker.DDL:
                conn.execute(statement)

    def test_librarian_registration_then_seal_auto_closes_and_audits(self):
        actor = "greenco-librarian"
        session = checker.activate(actor, "CI acceptance: bounded Librarian research batch")
        sid = session["session_id"]

        requested = checker.request_download(
            sid, actor, "https://example.org/green-co-reference"
        )
        transfer = requested["transfers"][0]["transfer_id"]
        checker.update_transfer(sid, transfer, actor, "start")

        # Seal stops new requests but deliberately allows this in-flight transfer
        # to finish and use the intended transferring -> registered transition.
        sealed = checker.seal(sid, actor)
        self.assertTrue(sealed["sealed"])
        self.assertEqual(sealed["status"], "active")

        content = b"CI-only reviewed Librarian registration evidence"
        completed = checker.update_transfer(
            sid, transfer, actor, "complete",
            content=content, registration_ref="matrix:ci-test:" + str(uuid.uuid4()),
        )
        self.assertEqual(completed["transfers"][0]["status"], "registered")
        self.assertEqual(completed["transfers"][0]["bytes_received"], len(content))
        self.assertEqual(completed["status"], "closed")
        self.assertEqual(completed["close_reason"], "batch_drained")

        with database.connection() as conn:
            events = conn.execute(
                "SELECT event_type,actor FROM connection_checker_events "
                "WHERE session_id=%s ORDER BY event_id",
                (sid,),
            ).fetchall()
        event_types = [row["event_type"] for row in events]
        self.assertEqual(events[0]["actor"], actor)
        self.assertIn("activated", event_types)
        self.assertIn("download_requested", event_types)
        self.assertIn("download_started", event_types)
        self.assertIn("download_registered", event_types)
        self.assertIn("batch_sealed", event_types)
        self.assertIn("session_auto_closed", event_types)

    def test_sealed_session_waits_for_pending_transfer_and_rejects_manual_close(self):
        actor = "greenco-librarian"
        sid = checker.activate(actor, "CI acceptance: pending transfer close guard")["session_id"]
        transfer = checker.request_download(
            sid, actor, "https://example.org/pending-reference"
        )["transfers"][0]["transfer_id"]
        checker.seal(sid, actor)

        with self.assertRaisesRegex(checker.CheckerError, "transfers are pending"):
            checker.close(sid, "emergency-admin")
        self.assertEqual(checker.status(sid)["status"], "active")

        failed = checker.update_transfer(
            sid, transfer, actor, "fail", error_code="ci_test_cancelled"
        )
        self.assertEqual(failed["status"], "closed")
        self.assertEqual(failed["close_reason"], "batch_drained")

    def test_runtime_schema_creation_remains_disabled(self):
        with self.assertRaisesRegex(checker.CheckerError, "Runtime schema creation is disabled"):
            checker.initialize()


if __name__ == "__main__":
    unittest.main()
