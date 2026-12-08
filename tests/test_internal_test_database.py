import unittest
from unittest.mock import Mock, patch

import internal_test_database as diagnostic


class InternalTestDatabaseTests(unittest.TestCase):
    def test_database_read_only_connection_sets_session_read_only(self):
        import database
        connection_context = Mock()
        connection_context.__enter__.return_value = Mock()
        with (
            patch.dict("os.environ", {"DATABASE_URL": "postgresql://configured"}),
            patch("database.psycopg.connect", return_value=connection_context) as connect,
        ):
            with database.read_only_connection() as conn:
                self.assertIs(conn, connection_context.__enter__.return_value)
        connect.assert_called_once_with(
            "postgresql://configured", row_factory=database.dict_row,
            connect_timeout=5, options="-c default_transaction_read_only=on -c statement_timeout=3000 -c lock_timeout=1000",
        )

    def test_internal_ledger_schema_initializes_once_per_database_url(self):
        import database
        class Connection:
            def __init__(self): self.calls = []
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def execute(self, statement): self.calls.append(statement)
        connection = Connection()
        previous = database._INTERNAL_TEST_LEDGER_SCHEMA_URL
        try:
            database._INTERNAL_TEST_LEDGER_SCHEMA_URL = None
            with (
                patch.dict("os.environ", {"DATABASE_URL": "postgresql://cache-test"}),
                patch("database.ledger_connection", return_value=connection) as ledger_connection,
            ):
                database.initialize_internal_test_ledger()
                database.initialize_internal_test_ledger()
            ledger_connection.assert_called_once()
            self.assertEqual(len(connection.calls), len(database.INTERNAL_TEST_LEDGER_SCHEMA))
        finally:
            database._INTERNAL_TEST_LEDGER_SCHEMA_URL = previous

    def test_owner_and_clone_gates_block_before_database_access(self):
        with patch("database.read_only_connection") as connection:
            result = diagnostic.run_read_only_acceptance(
                owner_approved=False, service_id=diagnostic.CLONE_SERVICE_ID,
            )
        self.assertEqual(result["status"], "blocked")
        connection.assert_not_called()

    def test_wrong_service_is_blocked(self):
        with patch("database.read_only_connection") as connection:
            result = diagnostic.run_read_only_acceptance(
                owner_approved=True, service_id="production-service",
                service_name="greenco-concierge-evolution-test",
            )
        self.assertEqual(result["status"], "blocked")
        connection.assert_not_called()

    def test_database_acceptance_uses_select_only_and_checks_audit_tables(self):
        cursor1 = Mock()
        cursor1.fetchone.return_value = {"connection_ok": 1}
        cursor2 = Mock()
        cursor2.fetchone.return_value = {
            "test_ledger": "greenco_internal_test_events",
            "worker_notes": "greenco_ai_worker_notes",
            "librarian_audit": "knowledge_access_audit",
        }
        connection = Mock()
        connection.__enter__.return_value.execute.side_effect = [cursor1, cursor2]
        with (
            patch.dict("os.environ", {"DATABASE_URL": "postgresql://configured"}),
            patch("database.read_only_connection", return_value=connection),
        ):
            result = diagnostic.run_read_only_acceptance(
                owner_approved=True, service_id=diagnostic.CLONE_SERVICE_ID,
            )
        self.assertEqual(result["status"], "passed")
        self.assertFalse(result["writes_performed"])
        self.assertFalse(result["ddl_performed"])
        self.assertFalse(result["matrix_changed"])
        queries = [call.args[0].strip().upper() for call in connection.__enter__.return_value.execute.call_args_list]
        self.assertTrue(all(query.startswith("SELECT") for query in queries))

    def test_database_errors_are_reported_without_exception_text(self):
        connection = Mock()
        connection.__enter__.return_value.execute.side_effect = RuntimeError("private connection detail")
        with (
            patch.dict("os.environ", {"DATABASE_URL": "postgresql://configured"}),
            patch("database.read_only_connection", return_value=connection),
        ):
            result = diagnostic.run_read_only_acceptance(
                owner_approved=True, service_id=diagnostic.CLONE_SERVICE_ID,
            )
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_type"], "RuntimeError")
        self.assertNotIn("private connection detail", str(result))


if __name__ == "__main__":
    unittest.main()
