import os
import unittest
from contextlib import contextmanager
from unittest.mock import patch

import greenco_knowledge_matrix as matrix
import greenco_knowledge_catalog as catalog


SAFE_ROLE = {
    "role_name": "greenco_matrix_reader",
    "is_superuser": False,
    "can_create_database": False,
    "can_create_roles": False,
    "can_assume_other_roles": False,
    "can_create_schema": False,
    "can_read_outside_matrix": False,
    "can_write_objects": False,
    "can_write_sequences": False,
}


class MatrixReaderRoleGateTests(unittest.TestCase):
    def _connection(self, row):
        class Cursor:
            def fetchone(self):
                return row

        class Connection:
            def execute(self, sql, args=None):
                self.sql = sql
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        return connection

    def test_verified_read_only_role_is_accepted(self):
        with (
            patch.object(matrix.database, "matrix_reader_database_url", return_value="postgresql://redacted"),
            patch.object(matrix.database, "matrix_reader_connection", side_effect=self._connection(dict(SAFE_ROLE))),
        ):
            result = matrix.require_matrix_reader()
        self.assertTrue(result["verified"])
        self.assertTrue(result["read_only"])
        self.assertEqual(result["role_name"], "greenco_matrix_reader")

    def test_any_effective_write_or_admin_privilege_is_rejected(self):
        unsafe_flags = (
            "is_superuser",
            "can_create_database",
            "can_create_roles",
            "can_assume_other_roles",
            "can_create_schema",
            "can_read_outside_matrix",
            "can_write_objects",
            "can_write_sequences",
        )
        for flag in unsafe_flags:
            with self.subTest(flag=flag):
                row = dict(SAFE_ROLE)
                row[flag] = True
                with (
                    patch.object(matrix.database, "matrix_reader_database_url", return_value="postgresql://redacted"),
                    patch.object(matrix.database, "matrix_reader_connection", side_effect=self._connection(row)),
                ):
                    with self.assertRaises(matrix.KnowledgeMatrixError):
                        matrix.require_matrix_reader()

    def test_missing_database_url_fails_closed(self):
        with patch.object(matrix.database, "matrix_reader_database_url", return_value=""):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "DATABASE_URL"):
                matrix.require_matrix_reader()

    def test_writer_is_disabled_without_explicit_owner_approval(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_MATRIX_WRITER_ENABLED": "false",
        }):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "writer is disabled"):
                matrix.require_matrix_writer()

    def test_writer_rejects_a_non_dedicated_database_role(self):
        row = dict(SAFE_ROLE)
        row["role_name"] = "greenco_concierge_db_user"
        with (
            patch.dict(os.environ, {
                "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
                "GREENCO_MATRIX_OWNER": "clone",
                "GREENCO_MATRIX_WRITER_ENABLED": "true",
                "GREENCO_MATRIX_WRITER_ROLE": "greenco_matrix_writer",
            }),
            patch.object(matrix.database, "matrix_writer_database_url", return_value="postgresql://redacted"),
            patch.object(matrix.database, "matrix_writer_connection", side_effect=self._connection(row)),
        ):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "does not match"):
                matrix.require_matrix_writer()

    def test_writer_rejects_write_grants_outside_the_matrix_allowlist(self):
        row = {
            "role_name": "greenco_matrix_writer",
            "is_superuser": False,
            "can_create_database": False,
            "can_create_roles": False,
            "can_assume_other_roles": False,
            "can_create_schema": False,
            "can_read_outside_matrix": False,
            "unsafe_table_grants": True,
            "unsafe_sequence_grants": False,
        }
        with (
            patch.dict(os.environ, {
                "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
                "GREENCO_MATRIX_OWNER": "clone",
                "GREENCO_MATRIX_WRITER_ENABLED": "true",
                "GREENCO_MATRIX_WRITER_ROLE": "greenco_matrix_writer",
            }),
            patch.object(matrix.database, "matrix_writer_database_url", return_value="postgresql://redacted"),
            patch.object(matrix.database, "matrix_writer_connection", side_effect=self._connection(row)),
        ):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "least-privilege"):
                matrix.require_matrix_writer()

    def test_catalog_data_reads_fail_before_query_when_reader_role_is_unverified(self):
        operations = (
            lambda: catalog.catalog_tree(),
            lambda: catalog.find_subcategories("engineering"),
            lambda: catalog.maintenance_report(),
            lambda: catalog.search_catalog("engineering"),
        )
        for operation in operations:
            with self.subTest(operation=operation):
                with (
                    patch.object(matrix, "require_matrix_reader", side_effect=matrix.KnowledgeMatrixError("reader blocked")),
                    patch.object(catalog.database, "connection") as connection,
                ):
                    with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "reader blocked"):
                        operation()
                    connection.assert_not_called()

    def test_existing_schema_never_runs_runtime_bootstrap_ddl(self):
        class Cursor:
            def fetchone(self):
                return {
                    "topics": "knowledge_topics",
                    "jurisdictions": "knowledge_jurisdictions",
                    "sources": "knowledge_sources",
                    "documents": "knowledge_documents",
                    "chunks": "knowledge_chunks",
                    "source_topics": "knowledge_source_topics",
                    "research_tasks": "knowledge_research_tasks",
                    "access_audit": "knowledge_access_audit",
                    "ingestion_runs": "knowledge_ingestion_runs",
                    "test_cases": "knowledge_test_cases",
                    "ownership": "knowledge_matrix_ownership",
                }

        class Connection:
            def execute(self, sql, args=None):
                self.sql = sql
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with (
            patch.object(matrix.database, "matrix_reader_database_url", return_value="postgresql://redacted"),
            patch.object(matrix.database, "matrix_reader_connection", side_effect=connection),
            patch.object(matrix.database, "initialize_once") as initialize,
            patch.dict(os.environ, {
                "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
                "GREENCO_MATRIX_OWNER": "clone",
                "GREENCO_MATRIX_SCHEMA_BOOTSTRAP_ENABLED": "false",
            }),
            patch.object(matrix, "_SCHEMA_READY", None),
        ):
            matrix.ensure_schema()
        initialize.assert_not_called()

    def test_missing_schema_requires_explicit_bootstrap_approval(self):
        class Cursor:
            def fetchone(self):
                return {"sources": None, "documents": None, "chunks": None, "research_tasks": None}

        class Connection:
            def execute(self, sql, args=None):
                self.sql = sql
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with (
            patch.object(matrix.database, "matrix_reader_database_url", return_value="postgresql://redacted"),
            patch.object(matrix.database, "matrix_reader_connection", side_effect=connection),
            patch.object(matrix.database, "initialize_once") as initialize,
            patch.dict(os.environ, {
                "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
                "GREENCO_MATRIX_OWNER": "clone",
                "GREENCO_MATRIX_SCHEMA_BOOTSTRAP_ENABLED": "false",
            }),
            patch.object(matrix, "_SCHEMA_READY", None),
        ):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "runtime DDL is disabled"):
                matrix.ensure_schema()
        initialize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
