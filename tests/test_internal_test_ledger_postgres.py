import os
import unittest
import uuid
from unittest.mock import patch

import database
import internal_test_ledger


@unittest.skipUnless(os.environ.get("DATABASE_URL", "").strip(),
                     "requires disposable PostgreSQL DATABASE_URL")
class InternalTestLedgerPostgresTests(unittest.TestCase):
    def test_ledger_persists_redacted_events_without_matrix_telemetry_wrapper(self):
        actor_id = "ledger-ci-" + uuid.uuid4().hex[:20]
        with patch("component_autoconnect.database_connection",
                   side_effect=AssertionError("ledger must bypass Matrix telemetry wrapper")):
            record = internal_test_ledger.record_test_run(
                actor_id=actor_id,
                status="passed",
                summary="CI token=do-not-persist contact ci-user@example.test",
                code_revision="a" * 40,
                environment_id="disposable-postgres-ci",
                profile="ledger_postgres_acceptance",
                details={
                    "api_key": "do-not-persist",
                    "contact": "ci-user@example.test",
                    "checks": {"passed": 4},
                },
            )
            events = internal_test_ledger.list_events(actor_id=actor_id, limit=10)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_id"], record["event_id"])
        self.assertEqual(events[0]["status"], "passed")

        with database.read_only_connection() as conn:
            row = conn.execute(
                "SELECT summary, details FROM greenco_internal_test_events WHERE event_id = %s",
                (uuid.UUID(record["event_id"]),),
            ).fetchone()
        self.assertNotIn("do-not-persist", row["summary"])
        self.assertNotIn("ci-user@example.test", row["summary"])
        self.assertEqual(row["details"]["api_key"], "[REDACTED]")
        self.assertNotIn("ci-user@example.test", row["details"]["contact"])

    def test_read_only_session_rejects_ddl(self):
        with database.read_only_connection() as conn:
            with self.assertRaises(Exception) as raised:
                conn.execute("CREATE TEMP TABLE greenco_read_only_probe (id INTEGER)")
        self.assertIn("ReadOnly", type(raised.exception).__name__)


if __name__ == "__main__":
    unittest.main()
