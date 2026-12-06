"""Disposable PostgreSQL integration tests for founder runtime enforcement."""
import os
import unittest

import database
import founder_runtime_guard as guard


@unittest.skipUnless(database.database_url(), "DATABASE_URL is required for disposable PostgreSQL acceptance")
class FounderRuntimeGuardPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.initialize_once()
        guard.ensure_schema()
        cls.actor = "founder@example.test"
        os.environ["GREENCO_FOUNDER_EMAIL"] = cls.actor

    def setUp(self):
        with database.connection() as conn:
            conn.execute(
                "UPDATE greenco_founder_runtime_control SET control_state='hold', reason='isolated test reset', updated_by='test' WHERE singleton=TRUE"
            )
            conn.execute("DELETE FROM greenco_founder_runtime_audit")

    def tearDown(self):
        with database.connection() as conn:
            conn.execute(
                "UPDATE greenco_founder_runtime_control SET control_state='hold', reason='isolated test cleanup', updated_by='test' WHERE singleton=TRUE"
            )

    def test_database_initial_state_is_hold_and_blocks_execution(self):
        status = guard.get_status()
        self.assertEqual(status["control_state"], "hold")
        self.assertFalse(status["execution_allowed"])
        self.assertFalse(guard.execution_allowed())

    def test_verified_founder_can_resume_and_hold_with_audited_transitions(self):
        running = guard.set_control_state(
            "running", self.actor, "isolated acceptance resume", guard.RESUME_CONFIRMATION
        )
        self.assertEqual(running["control_state"], "running")
        self.assertTrue(guard.execution_allowed())

        held = guard.set_control_state(
            "hold", self.actor, "isolated acceptance hold", guard.HOLD_CONFIRMATION
        )
        self.assertEqual(held["control_state"], "hold")
        self.assertFalse(guard.execution_allowed())

        with database.connection() as conn:
            rows = conn.execute(
                "SELECT previous_state, new_state, actor_email FROM greenco_founder_runtime_audit ORDER BY audit_id"
            ).fetchall()
        self.assertEqual([row["new_state"] for row in rows], ["running", "hold"])
        self.assertEqual(rows[0]["actor_email"], self.actor)

    def test_non_founder_is_rejected_without_changing_database_state(self):
        with self.assertRaises(guard.FounderControlError):
            guard.set_control_state(
                "running", "not-founder@example.test", "unauthorized attempt", guard.RESUME_CONFIRMATION
            )
        self.assertFalse(guard.execution_allowed())

    def test_retirement_request_is_terminal_and_non_destructive(self):
        result = guard.set_control_state(
            "retirement_requested", self.actor, "isolated acceptance retirement request",
            guard.RETIREMENT_CONFIRMATION,
        )
        self.assertEqual(result["control_state"], "retirement_requested")
        self.assertTrue(result["retirement_is_destructive"] is False)
        with self.assertRaises(guard.FounderControlError):
            guard.set_control_state(
                "running", self.actor, "attempt after retirement request", guard.RESUME_CONFIRMATION
            )


if __name__ == "__main__":
    unittest.main()
