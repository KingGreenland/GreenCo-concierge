import unittest
from contextlib import contextmanager
from unittest.mock import patch

import coordinator_work_orders


class FakeReadOnlyConnection:
    def __init__(self):
        self.calls = 0

    def execute(self, query):
        self.calls += 1
        if "GROUP BY service_scope, status" in query:
            return FakeRows([
                {"service_scope": "clone", "status": "queued", "count": 2}
            ])
        return FakeRows([
            {"service_scope": "clone", "source": "clone_concierge",
             "domain": "knowledge", "status": "queued",
             "operation": "index_local_library", "ai_id": "none", "count": 2}
        ])


class FakeRows:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows


class QueueScopeInventoryTests(unittest.TestCase):
    def test_scope_inventory_uses_read_only_connection_without_schema_initialization(self):
        fake = FakeReadOnlyConnection()

        @contextmanager
        def read_only():
            yield fake

        with patch("database.read_only_connection", side_effect=read_only) as ro, \
             patch.object(coordinator_work_orders, "initialize") as initialize:
            result = coordinator_work_orders.work_order_scope_inventory()

        ro.assert_called_once()
        initialize.assert_not_called()
        self.assertTrue(result["read_only"])
        self.assertFalse(result["legacy_unscoped_present"])
        self.assertEqual(result["total"], 2)
        self.assertEqual(fake.calls, 2)

    def test_scope_inventory_propagates_missing_schema_error_and_fails_closed(self):
        @contextmanager
        def unavailable():
            raise RuntimeError("schema not ready")
            yield

        with patch("database.read_only_connection", side_effect=unavailable), \
             patch.object(coordinator_work_orders, "initialize") as initialize:
            with self.assertRaises(RuntimeError):
                coordinator_work_orders.work_order_scope_inventory()
        initialize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
