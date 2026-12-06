"""Disposable PostgreSQL integration tests for AI registry persistence."""
import unittest
import uuid

import database
import greenco_ai_registry as registry


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the disposable PostgreSQL acceptance workflow")
class GreenCoAIRegistryPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.initialize_once()
        registry.ensure_schema()

    def setUp(self):
        self.ai_id = "registry-test-" + uuid.uuid4().hex
        registry.register_ai({
            "ai_id": self.ai_id,
            "name": "Disposable registry integration AI",
            "role": "PostgreSQL persistence test",
            "working_as": "Verifies registry creation and status persistence against disposable PostgreSQL.",
            "domain": "testing",
            "module_ref": "tests/test_greenco_ai_registry_postgres.py",
            "capabilities": ["registry_write", "registry_read"],
        })

    def tearDown(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM greenco_ai_registry_events WHERE ai_id=%s", (self.ai_id,))
            conn.execute("DELETE FROM greenco_ai_registry WHERE ai_id=%s", (self.ai_id,))

    def test_self_report_round_trip_persists_current_status_and_event(self):
        registry.report_self_status(self.ai_id, {
            "operational_state": "active",
            "evolution_state": "evolving",
            "implementation_state": "functional",
            "current_location": "disposable PostgreSQL integration test",
            "current_activity": "Verifying durable AI registry status write and read.",
            "working_as": "Tests durable AI self-report communication with PostgreSQL.",
            "reported_by": self.ai_id,
            "evidence": "PostgreSQL integration test",
        })
        current = registry.get_ai(self.ai_id)
        events = registry.list_events(ai_id=self.ai_id, limit=10)
        self.assertEqual(current["availability"], "available")
        self.assertEqual(current["current_status"]["operational_state"], "active")
        self.assertEqual(current["current_status"]["current_location"], "disposable PostgreSQL integration test")
        self.assertEqual(current["working_as"], "Tests durable AI self-report communication with PostgreSQL.")
        self.assertTrue(any(event["event_type"] == "self_report" for event in events))

    def test_find_me_heartbeat_round_trip_is_discoverable(self):
        registry.record_heartbeat(
            self.ai_id,
            note="disposable find-me heartbeat integration test",
            presence={
                "service_id": "disposable-test-service",
                "current_location": "greenco_librarian / test runtime",
                "current_activity": "Available for a bounded test assignment",
                "active_work_order_id": "none",
                "capabilities": ["knowledge_retrieval"],
                "availability": "available",
                "evolution_state": "evolving",
            },
        )
        discovered = registry.discover_ais(stale_after_seconds=300, limit=200)
        item = next(entry for entry in discovered if entry["ai_id"] == self.ai_id)
        self.assertTrue(item["signal_fresh"])
        self.assertEqual(
            item["current_status"]["presence"]["current_location"],
            "greenco_librarian / test runtime",
        )
        self.assertEqual(
            item["current_status"]["presence"]["active_work_order_id"],
            "none",
        )
        self.assertEqual(
            item["current_status"]["presence"]["availability"],
            "available",
        )

    def test_schema_migrates_legacy_event_constraint_to_allow_self_reports(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM greenco_ai_registry_events WHERE event_type='self_report'")
            conn.execute("ALTER TABLE greenco_ai_registry_events DROP CONSTRAINT IF EXISTS greenco_ai_registry_events_event_type_check")
            conn.execute("""ALTER TABLE greenco_ai_registry_events
                ADD CONSTRAINT greenco_ai_registry_events_event_type_check
                CHECK (event_type IN ('created','availability_changed','details_updated','heartbeat'))""")
        previous = registry._SCHEMA_READY_DATABASE_URL
        registry._SCHEMA_READY_DATABASE_URL = None
        try:
            registry.ensure_schema()
        finally:
            registry._SCHEMA_READY_DATABASE_URL = previous
        with database.connection() as conn:
            row = conn.execute("""
                SELECT pg_get_constraintdef(oid) AS definition
                FROM pg_constraint
                WHERE conrelid='greenco_ai_registry_events'::regclass
                  AND conname='greenco_ai_registry_events_event_type_check'
            """).fetchone()
        self.assertIsNotNone(row)
        self.assertIn("self_report", row["definition"])

    def test_schema_migration_is_idempotent_and_allows_self_report_events(self):
        registry.ensure_schema()
        registry.ensure_schema()
        with database.connection() as conn:
            row = conn.execute("""
                SELECT pg_get_constraintdef(oid) AS definition
                FROM pg_constraint
                WHERE conrelid='greenco_ai_registry_events'::regclass
                  AND conname='greenco_ai_registry_events_event_type_check'
            """).fetchone()
        self.assertIsNotNone(row)
        self.assertIn("self_report", row["definition"])


if __name__ == "__main__":
    unittest.main()
