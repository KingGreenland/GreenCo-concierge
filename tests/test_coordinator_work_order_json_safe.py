import json
import unittest
from datetime import datetime, timezone

import coordinator_work_orders


class CoordinatorWorkOrderJsonSafetyTests(unittest.TestCase):
    def test_adapter_result_normalizes_database_timestamps_before_completion(self):
        result = coordinator_work_orders._json_safe_object(
            {
                "verified": True,
                "created_at": datetime(2026, 12, 6, 2, 49, tzinfo=timezone.utc),
                "nested": {"sampled_at": datetime(2026, 12, 6, 2, 50, tzinfo=timezone.utc)},
            },
            "adapter result",
        )

        json.dumps(result)
        self.assertTrue(result["verified"])
        self.assertIsInstance(result["created_at"], str)
        self.assertIsInstance(result["nested"]["sampled_at"], str)

    def test_adapter_result_rejects_non_object_and_oversized_values(self):
        with self.assertRaises(coordinator_work_orders.WorkOrderError):
            coordinator_work_orders._json_safe_object([], "adapter result")

        with self.assertRaises(coordinator_work_orders.WorkOrderError):
            coordinator_work_orders._json_safe_object(
                {"verified": True, "payload": "x" * (coordinator_work_orders.MAX_PAYLOAD_BYTES + 1)},
                "adapter result",
            )


if __name__ == "__main__":
    unittest.main()
