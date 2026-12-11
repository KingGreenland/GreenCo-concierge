import ast
import unittest
from unittest.mock import patch

import database


class Result:
    def __init__(self, row=None):
        self.row = row
    def fetchone(self):
        return self.row


class ReadOnlyConnection:
    def __init__(self, missing=None):
        self.missing = missing
        self.queries = []
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def execute(self, query, args=()):
        self.queries.append((query, args))
        table = args[0].split(".", 1)[1]
        return Result({"relation": None if table == self.missing else table})


class DatabaseReadOnlySchemaTests(unittest.TestCase):
    def test_core_schema_verification_uses_select_only_queries(self):
        conn = ReadOnlyConnection()
        with patch.object(database, "application_read_only_connection", return_value=conn):
            result = database.verify_schema_read_only()
        self.assertTrue(result["ready"])
        self.assertEqual(len(result["tables_checked"]), len(database.CORE_SCHEMA_TABLES))
        self.assertEqual(len(conn.queries), len(database.CORE_SCHEMA_TABLES))
        for query, args in conn.queries:
            self.assertIn("SELECT to_regclass", query)
            self.assertNotRegex(query.upper(), r"CREATE|ALTER|DROP|DELETE|INSERT|UPDATE")
            self.assertEqual(len(args), 1)

    def test_core_schema_verification_fails_closed_on_missing_table(self):
        conn = ReadOnlyConnection(missing="program_artifacts")
        with patch.object(database, "application_read_only_connection", return_value=conn):
            with self.assertRaisesRegex(RuntimeError, "program_artifacts"):
                database.verify_schema_read_only()

    def test_application_read_connection_sets_transaction_read_only_and_attests_clone_db(self):
        from unittest.mock import MagicMock
        conn = MagicMock()
        connection_manager = MagicMock()
        connection_manager.__enter__.return_value = conn
        transaction_manager = MagicMock()
        conn.transaction.return_value = transaction_manager
        transaction_manager.__enter__.return_value = None
        with patch.object(database, "database_writes_enabled", return_value=True), \
             patch.object(database, "database_url", return_value="postgresql://clone-db"), \
             patch.object(database, "database_url_host_matches", return_value=True), \
             patch.object(database, "database_identity_matches", return_value=True), \
             patch.object(database.psycopg, "connect", return_value=connection_manager) as connect:
            with database.application_read_only_connection() as opened:
                self.assertIs(opened, conn)
        self.assertIn("default_transaction_read_only=on", connect.call_args.kwargs["options"])
        conn.execute.assert_any_call("SET TRANSACTION READ ONLY")

    def test_application_read_connection_fails_closed_before_connect_when_clone_scope_is_unverified(self):
        with patch.object(database, "database_writes_enabled", return_value=False), \
             patch.object(database.psycopg, "connect") as connect:
            with self.assertRaisesRegex(RuntimeError, "Clone database access is disabled"):
                with database.application_read_only_connection():
                    self.fail("unverified database connection was opened")
        connect.assert_not_called()

    def test_component_table_verifier_rejects_untrusted_identifiers_before_db_access(self):
        with patch.object(database, "application_read_only_connection") as connect:
            with self.assertRaises(ValueError):
                database.verify_tables_read_only(["member_accounts; DROP TABLE member_accounts"])
        connect.assert_not_called()

    def test_core_database_get_routes_do_not_call_schema_bootstrap(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        methods = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        get_method = max((node for node in methods if node.name == "do_GET"), key=lambda node: node.lineno)
        put_method = max((node for node in methods if node.name == "do_PUT"), key=lambda node: node.lineno)
        self.assertLess(get_method.lineno, put_method.lineno)
        get_source = ast.get_source_segment(source, get_method)
        self.assertIn("verify_tables_read_only(", get_source)
        self.assertNotIn(".initialize()", get_source)
        self.assertNotIn("member_commercial.ensure_member(member_id)", get_source)
        self.assertNotIn("member_identity.ensure_identity(", get_source)
        self.assertNotIn("greenco_ai_registry.ensure_schema()", get_source)
        self.assertNotIn("secure_concierge_transport.poll_outbound(", get_source)
        self.assertNotIn("greenco_ai_registry.ensure_schema()", get_source)


if __name__ == "__main__":
    unittest.main()
