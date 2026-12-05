import unittest

from commons_control_plane import build_migration_plan, valid_label


class CommonsControlPlaneTests(unittest.TestCase):
    def test_plan_is_explicitly_non_executing(self):
        plan = build_migration_plan(
            {"id": "workload-1", "active_node_id": "node-a"},
            {"id": "node-b", "status": "healthy"},
        )
        self.assertFalse(plan["execution_authorized"])
        self.assertEqual(plan["status"], "plan_only")
        self.assertTrue(plan["blocking_requirements"])

    def test_unhealthy_target_is_rejected(self):
        with self.assertRaises(ValueError):
            build_migration_plan(
                {"id": "workload-1", "active_node_id": "node-a"},
                {"id": "node-b", "status": "registered"},
            )

    def test_same_source_and_target_is_rejected(self):
        with self.assertRaises(ValueError):
            build_migration_plan(
                {"id": "workload-1", "active_node_id": "node-a"},
                {"id": "node-a", "status": "healthy"},
            )

    def test_labels_reject_whitespace_and_empty_values(self):
        self.assertTrue(valid_label("node-east"))
        self.assertFalse(valid_label(" "))
        self.assertFalse(valid_label(" node-east "))


if __name__ == "__main__":
    unittest.main()
