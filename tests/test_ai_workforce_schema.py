import unittest

import database


class WorkforceSchemaTests(unittest.TestCase):
    def test_workforce_tables_are_part_of_idempotent_application_schema(self):
        schema = "\n".join(database.SCHEMA_STATEMENTS)
        for table in (
            "ai_floor_registry",
            "ai_worker_registry",
            "ai_worker_work_tables",
            "ai_worker_work_notes",
            "ai_worker_heartbeats",
            "ai_information_matrix_entries",
            "ai_work_items",
            "ai_work_routing_events",
        ):
            with self.subTest(table=table):
                self.assertIn("CREATE TABLE IF NOT EXISTS " + table, schema)

    def test_workforce_schema_has_lifecycle_and_queue_safety_constraints(self):
        schema = "\n".join(database.SCHEMA_STATEMENTS)
        self.assertIn("planned", schema)
        self.assertIn("standby", schema)
        self.assertIn("lease_expires_at", schema)
        self.assertIn("ON DELETE RESTRICT", schema)
        self.assertIn("work_contract JSONB", schema)
        self.assertIn("matrix_entry_id", schema)
        self.assertIn("ai_worker_lifecycle_events", schema)


if __name__ == "__main__":
    unittest.main()
