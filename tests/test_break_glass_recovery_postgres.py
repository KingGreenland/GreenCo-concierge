"""Disposable PostgreSQL acceptance for the break-glass replay audit migration."""
from __future__ import annotations

import os
import unittest
import uuid
from pathlib import Path

import break_glass_recovery as recovery


_ENABLED = os.environ.get("GREENCO_BREAK_GLASS_POSTGRES_ACCEPTANCE") == "1"
_DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()


@unittest.skipUnless(_ENABLED and _DATABASE_URL, "requires the dedicated disposable PostgreSQL workflow")
class BreakGlassRecoveryPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        cls.psycopg = psycopg
        migration = Path(__file__).resolve().parents[1] / "migrations" / "20261209_break_glass_recovery.sql"
        with psycopg.connect(_DATABASE_URL) as connection:
            connection.execute(migration.read_text(encoding="utf-8"))

    def _token_id(self):
        return "ci_" + uuid.uuid4().hex

    def test_migration_creates_append_only_audit_and_helper_records_use(self):
        token_id = self._token_id()
        with self.psycopg.connect(_DATABASE_URL) as connection:
            self.assertTrue(recovery.record_token_use(
                connection, {"jti": token_id}, "diagnostics"
            ))
            row = connection.execute(
                "SELECT action, outcome FROM break_glass_recovery_events WHERE token_jti=%s",
                (token_id,),
            ).fetchone()
        self.assertEqual(row, ("diagnostics", "authorized"))

    def test_unique_token_identifier_prevents_replay(self):
        token_id = self._token_id()
        with self.psycopg.connect(_DATABASE_URL) as connection:
            with connection.transaction():
                recovery.record_token_use(connection, {"jti": token_id}, "diagnostics")
                with self.assertRaises(self.psycopg.errors.UniqueViolation):
                    with connection.transaction():
                        recovery.record_token_use(connection, {"jti": token_id}, "diagnostics")

    def test_database_trigger_rejects_update_and_delete(self):
        token_id = self._token_id()
        with self.psycopg.connect(_DATABASE_URL) as connection:
            recovery.record_token_use(connection, {"jti": token_id}, "recovery_manifest")
            with connection.transaction():
                with self.assertRaises(self.psycopg.errors.RaiseException):
                    with connection.transaction():
                        connection.execute(
                            "UPDATE break_glass_recovery_events SET outcome='changed' WHERE token_jti=%s",
                            (token_id,),
                        )
            with connection.transaction():
                with self.assertRaises(self.psycopg.errors.RaiseException):
                    with connection.transaction():
                        connection.execute(
                            "DELETE FROM break_glass_recovery_events WHERE token_jti=%s",
                            (token_id,),
                        )


if __name__ == "__main__":
    unittest.main()
