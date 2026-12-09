import unittest
from contextlib import contextmanager
from unittest.mock import patch

import greenco_knowledge_matrix


class MatrixConnectionCheckTests(unittest.TestCase):
    def _run_check(self, values):
        statements = []

        class Cursor:
            def fetchone(self):
                return values

        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with patch("greenco_knowledge_matrix.database.connection", side_effect=connection):
            result = greenco_knowledge_matrix.matrix_connection_check()
        return result, statements

    def test_matrix_check_is_read_only_and_requires_all_core_tables(self):
        values = {
            "knowledge_sources": True,
            "knowledge_documents": True,
            "knowledge_chunks": True,
            "knowledge_research_tasks": True,
            "knowledge_test_cases": True,
        }
        result, statements = self._run_check(values)
        self.assertTrue(result["ready"])
        self.assertTrue(result["read_only"])
        self.assertEqual(result["missing_tables"], [])
        self.assertIn("to_regclass", statements[0])
        self.assertNotIn("CREATE", statements[0].upper())
        self.assertNotIn("INSERT", statements[0].upper())

    def test_matrix_check_reports_missing_tables_without_creating_them(self):
        values = {
            "knowledge_sources": True,
            "knowledge_documents": True,
            "knowledge_chunks": False,
            "knowledge_research_tasks": True,
            "knowledge_test_cases": True,
        }
        result, statements = self._run_check(values)
        self.assertFalse(result["ready"])
        self.assertEqual(result["missing_tables"], ["knowledge_chunks"])
        self.assertNotIn("CREATE", statements[0].upper())


if __name__ == "__main__":
    unittest.main()
