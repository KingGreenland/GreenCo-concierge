import os
import tempfile
import unittest

from examples.generated_programs.greenco_work_order_manager.v1 import WorkOrderManager as V1
from examples.generated_programs.greenco_work_order_manager.v2 import WorkOrderManager as V2, WorkOrderError

class WorkOrderManagerUpgradeTests(unittest.TestCase):
    def setUp(self):
        handle, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(handle)

    def tearDown(self):
        if os.path.exists(self.path):
            os.unlink(self.path)

    def test_v1_to_v2_upgrade_preserves_records_and_history(self):
        v1 = V1(self.path)
        order = v1.create("Service generator", "Inspect coolant circuit.", priority="urgent")
        v1.assign(order["id"], "field-team")
        before_history = v1.history(order["id"])
        v1.close()

        v2 = V2(self.path)
        upgraded = v2.get(order["id"])
        self.assertEqual(upgraded["title"], "Service generator")
        self.assertEqual(upgraded["assignee"], "field-team")
        self.assertEqual(upgraded["status"], "new")
        self.assertEqual(upgraded["tags"], [])
        self.assertEqual(len(v2.history(order["id"])), len(before_history) + 1)
        self.assertEqual(v2.history(order["id"])[-1]["action"], "schema_upgraded")
        self.assertEqual(v2.connection.execute("SELECT version FROM schema_meta").fetchone()[0], 2)
        v2.close()

    def test_v2_upgrade_is_idempotent_and_preserves_v1_api(self):
        v1 = V1(self.path)
        order = v1.create("Check valves", "Inspect seals.")
        v1.close()
        v2 = V2(self.path)
        event_count = len(v2.history(order["id"]))
        report = v2.upgrade_schema()
        self.assertFalse(report["migrated"])
        self.assertEqual(len(v2.history(order["id"])), event_count)
        self.assertEqual(v2.transition(order["id"], "accepted")["status"], "accepted")
        v2.close()

    def test_v2_metadata_and_overdue_query(self):
        v2 = V2(self.path)
        order = v2.create("Clean filter", "Replace if damaged.")
        updated = v2.set_metadata(order["id"], due_at="2026-01-01T00:00:00+00:00", tags=["plant", "urgent", "plant"])
        self.assertEqual(updated["tags"], ["plant", "urgent"])
        self.assertEqual(len(v2.list_overdue(now_iso="2026-02-01T00:00:00+00:00")), 1)
        v2.transition(order["id"], "in_progress")
        v2.transition(order["id"], "completed")
        self.assertEqual(v2.list_overdue(now_iso="2026-02-01T00:00:00+00:00"), [])
        v2.close()

    def test_due_dates_require_iso8601_and_are_normalized(self):
        v2 = V2(self.path)
        order = v2.create("Normalize due date", "Use UTC consistently.")
        updated = v2.set_metadata(order["id"], due_at="2026-03-01T12:00:00-05:00")
        self.assertEqual(updated["due_at"], "2026-03-01T17:00:00+00:00")
        with self.assertRaises(WorkOrderError):
            v2.set_metadata(order["id"], due_at="not-a-date")
        with self.assertRaises(WorkOrderError):
            v2.list_overdue(now_iso="not-a-date")
        v2.close()

    def test_upgrade_rejects_newer_unknown_schema(self):
        v1 = V1(self.path)
        v1.connection.execute("UPDATE schema_meta SET version=99")
        v1.connection.commit()
        v1.close()
        with self.assertRaises(WorkOrderError):
            V2(self.path)

    def test_v2_rejects_bad_metadata(self):
        v2 = V2(self.path)
        order = v2.create("Plan inspection", "Check the line.")
        with self.assertRaises(WorkOrderError):
            v2.set_metadata(order["id"], tags="not-a-list")
        with self.assertRaises(WorkOrderError):
            v2.set_metadata(order["id"], tags=[""])
        v2.close()

if __name__ == "__main__":
    unittest.main()
