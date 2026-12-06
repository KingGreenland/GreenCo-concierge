"""Disposable PostgreSQL acceptance for per-agent work tables."""
import unittest
import uuid

import database
import greenco_ai_registry
import greenco_agent_work_tables as work_tables


class AgentWorkTablePostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not database.database_url():
            raise unittest.SkipTest("DATABASE_URL is not configured for PostgreSQL acceptance.")
        greenco_ai_registry.register_core_components()

    def test_every_registered_ai_has_a_distinct_physical_work_table(self):
        tables = [
            work_tables.ensure_agent_work_table(item["ai_id"])
            for item in greenco_ai_registry.CORE_AI_COMPONENTS
        ]
        self.assertEqual(len(tables), 15)
        self.assertEqual(len(set(tables)), 15)

    def test_assignment_and_result_receipts_round_trip(self):
        ai_id = "greenco-librarian"
        work_id = str(uuid.uuid4())
        table = work_tables.table_name_for(ai_id)
        try:
            work_tables.record_assignment(ai_id, {
                "work_order_id": work_id,
                "domain": "knowledge",
                "objective": "PostgreSQL acceptance work-table round trip",
                "priority": 80,
                "required_capabilities": ["knowledge_retrieval"],
                "dependencies": [],
                "attempts": 1,
                "payload": {"note": "Canonical payload remains in coordinator queue."},
            })
            self.assertTrue(work_tables.mark_started(ai_id, work_id, 1))
            self.assertTrue(work_tables.record_result(ai_id, work_id, {
                "verified": True,
                "completion_kind": "acceptance_test",
                "evidence_ref": "postgres-acceptance:" + work_id,
                "work_notes": ["Work item receipt persisted."],
            }))
            self.assertTrue(work_tables.mark_completed(ai_id, work_id))
            rows = work_tables.list_agent_work_items(ai_id, limit=20)
            match = next(row for row in rows if row["source_work_order_id"] == work_id)
            self.assertEqual(match["status"], "completed")
            self.assertEqual(match["evidence_ref"], "postgres-acceptance:" + work_id)
        finally:
            with database.connection() as conn:
                conn.execute(f'DELETE FROM "{table}" WHERE source_work_order_id=%s::uuid', (work_id,))


if __name__ == "__main__":
    unittest.main()
