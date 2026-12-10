import os
import unittest
from contextlib import nullcontext
from unittest.mock import patch

import database


class DatabaseAccessGateTests(unittest.TestCase):
    def test_database_access_requires_exact_clone_service_and_isolation_flag(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True):
            self.assertFalse(database.database_writes_enabled())
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "false",
        }, clear=True):
            self.assertFalse(database.database_writes_enabled())
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "synthetic.invalid",
            "DATABASE_URL": "postgresql://user:pass@synthetic.invalid/greenco_clone_matrix",
        }, clear=True):
            self.assertTrue(database.database_writes_enabled())

    def test_normal_database_connection_is_blocked_without_clone_isolation(self):
        for service_id, enabled in (("srv-not-clone", "true"), (database.CLONE_SERVICE_ID, "false")):
            with self.subTest(service_id=service_id, enabled=enabled), patch.dict(os.environ, {
                "RENDER_SERVICE_ID": service_id,
                "GREENCO_CLONE_DB_ISOLATED": enabled,
            }, clear=True), patch.object(database, "database_url", return_value="postgresql://synthetic.invalid/db"), patch.object(
                database.component_autoconnect, "database_connection"
            ) as connector:
                with self.assertRaisesRegex(RuntimeError, "database access is disabled"):
                    with database.connection():
                        self.fail("database connection must not open")
                connector.assert_not_called()

    def test_normal_database_connection_opens_only_after_exact_clone_approval(self):
        class Cursor:
            def fetchone(self):
                return {"database_name": "greenco_clone_matrix"}
        class FakeConnection:
            def execute(self, sql):
                self.query = sql
                return Cursor()
        fake_connection = FakeConnection()
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "synthetic.invalid",
            "DATABASE_URL": "postgresql://user:pass@synthetic.invalid/greenco_clone_matrix",
        }, clear=True), patch.object(database, "database_url", return_value="postgresql://user:pass@synthetic.invalid/greenco_clone_matrix"), patch.object(
            database.component_autoconnect, "database_connection", return_value=nullcontext(fake_connection)
        ) as connector:
            with database.connection() as conn:
                self.assertIs(conn, fake_connection)
        connector.assert_called_once_with("postgresql://user:pass@synthetic.invalid/greenco_clone_matrix")

    def test_clone_database_access_requires_expected_database_name(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True):
            self.assertFalse(database.database_writes_enabled())

    def test_database_identity_mismatch_is_rejected(self):
        class Cursor:
            def fetchone(self):
                return {"database_name": "master_database"}
        class FakeConnection:
            def execute(self, sql):
                return Cursor()
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
        }, clear=True):
            self.assertFalse(database.database_identity_matches(FakeConnection()))

    def test_normal_connection_refuses_master_database_even_with_clone_flags(self):
        class Cursor:
            def fetchone(self):
                return {"database_name": "master_database"}
        class FakeConnection:
            def execute(self, sql):
                return Cursor()
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "synthetic.invalid",
        }, clear=True), patch.object(database, "database_url", return_value="postgresql://synthetic.invalid/db"), patch.object(
            database.component_autoconnect, "database_connection",
            return_value=nullcontext(FakeConnection()),
        ):
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                with database.connection():
                    self.fail("mismatched database must never be yielded")

    def test_normal_connection_refuses_wrong_host_before_connecting(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
        }, clear=True), patch.object(
            database, "database_url", return_value="postgresql://master-db.synthetic.invalid/db"
        ), patch.object(database.component_autoconnect, "database_connection") as connector:
            with self.assertRaisesRegex(RuntimeError, "host does not match"):
                with database.connection():
                    self.fail("wrong database host must be rejected before connecting")
            connector.assert_not_called()


    def test_database_url_must_match_exact_clone_database_name_and_port(self):
        env = {
            "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_PORT": "5432",
        }
        with patch.dict(os.environ, env, clear=True):
            self.assertTrue(database.database_url_host_matches(
                "postgresql://reader:pass@clone-db.synthetic.invalid:5432/greenco_clone_matrix"
            ))
            self.assertFalse(database.database_url_host_matches(
                "postgresql://reader:pass@clone-db.synthetic.invalid:5433/greenco_clone_matrix"
            ))
            self.assertFalse(database.database_url_host_matches(
                "postgresql://reader:pass@clone-db.synthetic.invalid:5432/master_database"
            ))

    def test_invalid_owner_database_port_closes_database_gate(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
            "GREENCO_CLONE_DATABASE_PORT": "70000",
        }, clear=True):
            self.assertFalse(database.database_writes_enabled())

    def test_database_host_allowlist_rejects_non_postgresql_url_schemes(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
        }, clear=True):
            self.assertFalse(database.database_url_host_matches("https://clone-db.synthetic.invalid/db"))

    def test_database_writes_require_owner_configured_host(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
        }, clear=True):
            self.assertFalse(database.database_writes_enabled())

    def test_schema_initialization_is_deferred_until_clone_database_isolation(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True), patch.object(database, "connection") as connection:
            self.assertFalse(database.initialize())
            self.assertFalse(database.initialize_once())
        connection.assert_not_called()

    def test_read_only_diagnostics_refuse_wrong_host_before_connecting(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
        }, clear=True), patch.object(
            database, "database_url", return_value="postgresql://master-db.synthetic.invalid/db"
        ), patch.object(database.psycopg, "connect") as connect:
            with self.assertRaisesRegex(RuntimeError, "host does not match"):
                with database.read_only_connection():
                    self.fail("wrong host must not be contacted by diagnostics")
            connect.assert_not_called()

    def test_read_only_database_diagnostics_require_clone_owner_approval(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
        }, clear=True), patch.object(database.psycopg, "connect") as connect:
            with self.assertRaisesRegex(RuntimeError, "Protected database diagnostics require"):
                with database.read_only_connection():
                    self.fail("diagnostic connection must not open")
        connect.assert_not_called()


    def test_matrix_reader_is_select_only_and_rejects_access_to_other_tables(self):
        from contextlib import nullcontext

        class Cursor:
            def __init__(self, one=None, many=None):
                self.one, self.many = one, many
            def fetchone(self):
                return self.one
            def fetchall(self):
                return self.many or []

        class FakeConnection:
            def __init__(self, extra_table=False, unsafe_function=False, extra_membership=False):
                self.extra_table = extra_table
                self.unsafe_function = unsafe_function
                self.extra_membership = extra_membership
                self.statements = []
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def transaction(self):
                return nullcontext()
            def execute(self, sql):
                self.statements.append(sql)
                if "current_database()" in sql:
                    return Cursor({"database_name": "greenco_clone_matrix"})
                if "FROM pg_auth_members" in sql:
                    return Cursor(many=([{"granted_role": "member_data_reader"}] if self.extra_membership else []))
                if "FROM pg_proc p" in sql:
                    return Cursor(many=([{"schema_name": "public", "function_name": "read_private_data", "can_execute": True}] if self.unsafe_function else []))
                if "FROM pg_class c" in sql:
                    rows = [
                        {"schema_name": "public", "object_name": table,
                         "object_kind": "r", "is_owner": False,
                         "can_select": True, "can_write": False}
                        for table in ("knowledge_sources", "knowledge_documents",
                                      "knowledge_chunks", "knowledge_jurisdictions")
                    ]
                    if self.extra_table:
                        rows.append({"schema_name": "public", "object_name": "member_accounts",
                                     "object_kind": "r", "is_owner": False,
                                     "can_select": True, "can_write": False})
                    return Cursor(many=rows)
                if "FROM pg_roles" in sql:
                    return Cursor({"rolsuper": False, "rolcreatedb": False,
                                   "rolcreaterole": False, "rolreplication": False,
                                   "rolbypassrls": False})
                if "FROM pg_namespace" in sql:
                    return Cursor(many=[{"schema_name": "public", "can_create": False}])
                return Cursor()

        env = {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_DB_ISOLATED": "false",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
            "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
            "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL":
                "postgresql://reader:pass@clone-db.synthetic.invalid/greenco_clone_matrix",
        }
        fake = FakeConnection()
        with patch.dict(os.environ, env, clear=True), patch.object(
            database.psycopg, "connect", return_value=fake
        ) as connect:
            with database.matrix_read_only_connection() as conn:
                self.assertIs(conn, fake)
            self.assertFalse(database.database_writes_enabled())
        self.assertIn("default_transaction_read_only=on", connect.call_args.kwargs["options"])
        self.assertTrue(any("has_table_privilege" in sql for sql in fake.statements))

        extra = FakeConnection(extra_table=True)
        with patch.dict(os.environ, env, clear=True), patch.object(
            database.psycopg, "connect", return_value=extra
        ):
            with self.assertRaisesRegex(RuntimeError, "strict read-only table allowlist"):
                with database.matrix_read_only_connection():
                    self.fail("reader with access to member records must be rejected")

        unsafe_function = FakeConnection(unsafe_function=True)
        with patch.dict(os.environ, env, clear=True), patch.object(
            database.psycopg, "connect", return_value=unsafe_function
        ):
            with self.assertRaisesRegex(RuntimeError, "SECURITY DEFINER"):
                with database.matrix_read_only_connection():
                    self.fail("reader must not execute user-defined security-definer functions")

        extra_membership = FakeConnection(extra_membership=True)
        with patch.dict(os.environ, env, clear=True), patch.object(
            database.psycopg, "connect", return_value=extra_membership
        ):
            with self.assertRaisesRegex(RuntimeError, "member of any other PostgreSQL role"):
                with database.matrix_read_only_connection():
                    self.fail("reader must not inherit or switch to another role")



if __name__ == "__main__":
    unittest.main()
