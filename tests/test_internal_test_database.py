import unittest
from unittest.mock import MagicMock, Mock, patch

import internal_test_database as diagnostic


class InternalTestDatabaseTests(unittest.TestCase):
    def test_database_read_only_connection_sets_session_read_only(self):
        import database
        connection_context = MagicMock()
        connection_context.__enter__.return_value = MagicMock()
        connection_context.__enter__.return_value.transaction.return_value = MagicMock()
        connection_context.__enter__.return_value.execute.return_value.fetchone.return_value = {"database_name": "greenco_clone_matrix"}
        with (
            patch.dict("os.environ", {"DATABASE_URL": "postgresql://user:pass@configured/greenco_clone_matrix", "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID, "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true", "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix", "GREENCO_CLONE_DATABASE_HOST": "configured"}),
            patch("database.psycopg.connect", return_value=connection_context) as connect,
        ):
            with database.read_only_connection() as conn:
                self.assertIs(conn, connection_context.__enter__.return_value)
        connect.assert_called_once_with(
            "postgresql://user:pass@configured/greenco_clone_matrix", row_factory=database.dict_row,
            connect_timeout=5, options="-c default_transaction_read_only=on -c statement_timeout=3000 -c lock_timeout=1000",
        )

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
            "operational_log": "greenco_operational_events",
            "agent_registry": "greenco_ai_registry",
            "knowledge_documents": "knowledge_documents",
            "knowledge_chunks": "knowledge_chunks",
            "librarian_audit": "knowledge_access_audit",
            "librarian_catalog": "knowledge_catalog_nodes",
        }
        cursor3 = Mock()
        cursor3.fetchone.return_value = {
            "rolsuper": False, "rolcreatedb": False, "rolcreaterole": False,
            "rolreplication": False, "rolbypassrls": False,
        }
        cursor4 = Mock()
        cursor4.fetchall.return_value = [
            {"schema_name": "public", "object_name": table, "object_kind": "r",
             "is_owner": False, "can_select": True, "can_write": False}
            for table in ("knowledge_sources", "knowledge_documents", "knowledge_chunks", "knowledge_jurisdictions")
        ]
        cursor5 = Mock()
        cursor5.fetchall.return_value = [{"schema_name": "public", "can_create": False}]
        connection = MagicMock()
        connection.__enter__.return_value.execute.side_effect = [cursor1, cursor2, cursor3, cursor4, cursor5]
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
        self.assertTrue(result["matrix_reader_role_safe"])
        self.assertEqual(result["matrix_extra_select_tables"], [])
        self.assertEqual(result["matrix_writable_object_count"], 0)
        queries = [call.args[0].strip().upper() for call in connection.__enter__.return_value.execute.call_args_list]
        self.assertTrue(all(query.startswith("SELECT") for query in queries))

    def test_database_errors_are_reported_without_exception_text(self):
        connection = MagicMock()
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


    def test_shared_or_privileged_database_role_is_not_accepted_as_matrix_reader(self):
        cursor1 = Mock()
        cursor1.fetchone.return_value = {"connection_ok": 1}
        cursor2 = Mock()
        cursor2.fetchone.return_value = {
            "operational_log": "greenco_operational_events",
            "agent_registry": "greenco_ai_registry",
            "knowledge_documents": "knowledge_documents",
            "knowledge_chunks": "knowledge_chunks",
            "librarian_audit": "knowledge_access_audit",
            "librarian_catalog": "knowledge_catalog_nodes",
        }
        cursor3 = Mock()
        cursor3.fetchone.return_value = {
            "rolsuper": True, "rolcreatedb": False, "rolcreaterole": False,
            "rolreplication": False, "rolbypassrls": False,
        }
        cursor4 = Mock()
        cursor4.fetchall.return_value = [
            {"schema_name": "public", "object_name": table, "object_kind": "r",
             "is_owner": False, "can_select": True, "can_write": False}
            for table in ("knowledge_sources", "knowledge_documents", "knowledge_chunks",
                          "knowledge_jurisdictions", "member_accounts")
        ]
        cursor5 = Mock()
        cursor5.fetchall.return_value = [{"schema_name": "public", "can_create": False}]
        connection = MagicMock()
        connection.__enter__.return_value.execute.side_effect = [cursor1, cursor2, cursor3, cursor4, cursor5]
        with (
            patch.dict("os.environ", {"DATABASE_URL": "postgresql://configured"}),
            patch("database.read_only_connection", return_value=connection),
        ):
            result = diagnostic.run_read_only_acceptance(
                owner_approved=True, service_id=diagnostic.CLONE_SERVICE_ID,
            )
        self.assertEqual(result["status"], "passed")
        self.assertFalse(result["matrix_reader_role_safe"])
        self.assertIn("public.member_accounts", result["matrix_extra_select_tables"])
        self.assertFalse(result["writes_performed"])


if __name__ == "__main__":
    unittest.main()
