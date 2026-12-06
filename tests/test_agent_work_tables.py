import unittest
from contextlib import contextmanager
from unittest.mock import patch

import greenco_agent_work_tables as work_tables


class Cursor:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self):
        self.statements = []

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if "INSERT INTO" in sql and "RETURNING" in sql:
            return Cursor({
                "work_item_id": "11111111-1111-4111-8111-111111111111",
                "source_work_order_id": "11111111-1111-4111-8111-111111111111",
                "ai_id": "greenco-librarian",
                "status": "queued",
                "attempts": 1,
            })
        if "RETURNING work_item_id" in sql:
            return Cursor({"work_item_id": "11111111-1111-4111-8111-111111111111"})
        if "SELECT work_item_id::text" in sql:
            return Cursor(rows=[{"ai_id": "greenco-librarian", "status": "completed"}])
        return Cursor()


class AgentWorkTableTests(unittest.TestCase):
    def setUp(self):
        self.connection = Connection()

        @contextmanager
        def connection():
            yield self.connection

        self.db_patch = patch("database.connection", connection)
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)
        self.registry_patch = patch("greenco_ai_registry.get_ai", return_value={"ai_id": "greenco-librarian"})
        self.registry_patch.start()
        self.addCleanup(self.registry_patch.stop)

    def test_table_names_are_deterministic_safe_and_distinct(self):
        one = work_tables.table_name_for("greenco-master-concierge")
        two = work_tables.table_name_for("greenco-librarian")
        self.assertNotEqual(one, two)
        self.assertTrue(one.startswith("greenco_ai_work_"))
        self.assertLessEqual(len(one), 63)
        self.assertEqual(one, work_tables.table_name_for("greenco-master-concierge"))

    def test_invalid_or_unregistered_identity_cannot_access_work_table(self):
        with self.assertRaises(work_tables.AgentWorkTableError):
            work_tables.table_name_for("not a valid identity")
        with patch("greenco_ai_registry.get_ai", return_value=None):
            with self.assertRaisesRegex(work_tables.AgentWorkTableError, "Unregistered"):
                work_tables.ensure_agent_work_table("greenco-librarian")

    def test_registered_ai_gets_a_dedicated_table_and_status_index(self):
        table = work_tables.ensure_agent_work_table("greenco-librarian")
        sql = "\n".join(statement for statement, _ in self.connection.statements)
        self.assertIn('CREATE TABLE IF NOT EXISTS "' + table + '"', sql)
        self.assertIn("idx_" + table[-42:] + "_status", sql)

    def test_assignment_lifecycle_records_metadata_and_receipt_without_payload_copy(self):
        work_id = "11111111-1111-4111-8111-111111111111"
        assignment = {
            "work_order_id": work_id, "domain": "knowledge",
            "objective": "Index approved reference material", "priority": 70,
            "required_capabilities": ["knowledge_retrieval"], "dependencies": [],
            "attempts": 1, "payload": {"api_key": "never-copy-this"},
        }
        row = work_tables.record_assignment("greenco-librarian", assignment)
        self.assertEqual(row["ai_id"], "greenco-librarian")
        self.assertTrue(work_tables.mark_started("greenco-librarian", work_id, 1))
        self.assertTrue(work_tables.record_result("greenco-librarian", work_id, {
            "verified": True, "completion_kind": "index_complete",
            "evidence_ref": "matrix-index:abc", "work_notes": ["Indexed approved files"],
        }))
        self.assertTrue(work_tables.mark_completed("greenco-librarian", work_id))
        items = work_tables.list_agent_work_items("greenco-librarian")
        self.assertEqual(items[0]["ai_id"], "greenco-librarian")
        self.assertEqual(items[0]["status"], "completed")
        sql = "\n".join(statement for statement, _ in self.connection.statements)
        self.assertNotIn("api_key", sql)
        self.assertNotIn("payload", sql.lower())


if __name__ == "__main__":
    unittest.main()
