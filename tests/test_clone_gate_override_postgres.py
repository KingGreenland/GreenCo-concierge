"""Disposable PostgreSQL acceptance for Clone gate overrides.

This suite is opt-in and only runs in the dedicated CI PostgreSQL service.
It never connects to a configured Render or production database.
"""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

import psycopg
import database
import clone_gate_override_store as store


ENABLED = os.environ.get("GREENCO_GATE_POSTGRES_ACCEPTANCE") == "true"


@unittest.skipUnless(ENABLED, "requires dedicated disposable PostgreSQL CI service")
class CloneGateOverridePostgresAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not ENABLED:
            return
        root = Path(__file__).resolve().parents[1]
        migration = (root / "migrations" / "20261212_clone_gate_overrides.sql").read_text(
            encoding="utf-8"
        )
        with database.connection() as conn:
            conn.execute(migration)
            conn.execute(migration)  # migration must be safely repeatable

    def test_migration_creates_both_tables_and_status_defaults(self):
        result = store.status("postgres-acceptance-missing-gate")
        self.assertEqual(result["state"], "NORMAL_OPERATIONAL")
        self.assertEqual(result["revision"], 0)
        self.assertTrue(result["persisted"])

    def test_three_state_transitions_persist_and_survive_new_connections(self):
        gate_id = "postgres-acceptance-three-state"
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        opened = store.set_state(
            gate_id=gate_id, state="OPEN", actor="ci-owner@example.test",
            purpose="disposable PostgreSQL acceptance", expires_at=expiry,
            approval_ref="ci-three-state-open",
        )
        self.assertEqual(opened["state"], "OPEN")
        self.assertTrue(opened["verified"])

        closed = store.set_state(
            gate_id=gate_id, state="CLOSED", actor="ci-owner@example.test",
            purpose="", expires_at=None, approval_ref="ci-three-state-close",
        )
        self.assertEqual(closed["state"], "CLOSED")
        persisted = store.status(gate_id)
        self.assertEqual(persisted["state"], "CLOSED")
        self.assertEqual(persisted["revision"], 2)
        self.assertEqual(persisted["approval_ref"], "ci-three-state-close")

        normal = store.set_state(
            gate_id=gate_id, state="NORMAL_OPERATIONAL",
            actor="ci-owner@example.test", purpose="", expires_at=None,
            approval_ref="ci-three-state-normal",
        )
        self.assertEqual(normal["state"], "NORMAL_OPERATIONAL")
        self.assertEqual(store.status(gate_id)["revision"], 3)

    def test_concurrent_transitions_are_serialized_and_audited(self):
        gate_id = "postgres-acceptance-concurrent"
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()

        def open_gate():
            return store.set_state(
                gate_id=gate_id, state="OPEN", actor="ci-owner@example.test",
                purpose="concurrent disposable acceptance", expires_at=expiry,
                approval_ref="ci-concurrent-open",
            )

        def close_gate():
            return store.set_state(
                gate_id=gate_id, state="CLOSED", actor="ci-owner@example.test",
                purpose="", expires_at=None, approval_ref="ci-concurrent-close",
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda fn: fn(), (open_gate, close_gate)))
        self.assertEqual({item["state"] for item in results}, {"OPEN", "CLOSED"})
        status = store.status(gate_id)
        self.assertIn(status["state"], {"OPEN", "CLOSED"})
        self.assertEqual(status["revision"], 2)
        with database.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM clone_gate_override_events WHERE gate_id=%s",
                (gate_id,),
            ).fetchone()
        self.assertEqual(row["total"], 2)

    def test_expired_open_override_is_reset_and_audited(self):
        gate_id = "postgres-acceptance-expiry"
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        store.set_state(
            gate_id=gate_id, state="OPEN", actor="ci-owner@example.test",
            purpose="expiry acceptance", expires_at=expiry,
            approval_ref="ci-expiry-open",
        )
        with database.connection() as conn:
            conn.execute(
                "UPDATE clone_gate_overrides SET expires_at=NOW()-INTERVAL '1 second' "
                "WHERE gate_id=%s",
                (gate_id,),
            )
        self.assertEqual(store.get_state(gate_id), "NORMAL_OPERATIONAL")
        status = store.status(gate_id)
        self.assertEqual(status["state"], "NORMAL_OPERATIONAL")
        self.assertIsNone(status["expires_at"])
        with database.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM clone_gate_override_events "
                "WHERE gate_id=%s AND event_type='gate_override_expired'",
                (gate_id,),
            ).fetchone()
        self.assertEqual(row["total"], 1)

    def test_database_constraints_reject_missing_or_overlong_open_expiry(self):
        invalid_rows = (
            (
                "postgres-acceptance-invalid-open-missing-expiry",
                "INSERT INTO clone_gate_overrides "
                "(gate_id,state,actor,purpose,approval_ref,expires_at) "
                "VALUES (%s,'OPEN','ci-owner@example.test','bad','ci-invalid',NULL)",
            ),
            (
                "postgres-acceptance-invalid-open-long-expiry",
                "INSERT INTO clone_gate_overrides "
                "(gate_id,state,actor,purpose,approval_ref,expires_at) "
                "VALUES (%s,'OPEN','ci-owner@example.test','bad','ci-invalid',"
                "NOW()+INTERVAL '31 minutes')",
            ),
        )
        for gate_id, statement in invalid_rows:
            with self.subTest(gate_id=gate_id):
                with self.assertRaises(psycopg.errors.CheckViolation):
                    with database.connection() as conn:
                        conn.execute(statement, (gate_id,))


if __name__ == "__main__":
    unittest.main()
