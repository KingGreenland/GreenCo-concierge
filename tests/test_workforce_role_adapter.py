import unittest

from workforce_role_adapter import ROLE_BINDINGS, build_workforce_inventory


class WorkforceRoleAdapterTests(unittest.TestCase):
    def test_maps_nine_logical_roles_without_duplicate_runtime_registry(self):
        inventory = build_workforce_inventory([])
        self.assertEqual(inventory["role_count"], 9)
        self.assertEqual(inventory["runtime_registry"], "greenco_ai_registry")
        self.assertEqual(inventory["task_queue"], "coordinator_work_orders")
        self.assertFalse(inventory["duplicate_registry_created"])
        self.assertFalse(inventory["runtime_instances_verified"])

    def test_command_roles_are_bound_to_clone_identities_not_master(self):
        inventory = build_workforce_inventory([])
        concierge = next(item for item in inventory["roles"] if item["role_id"] == "clone_concierge")
        control = next(item for item in inventory["roles"] if item["role_id"] == "clone_control")
        self.assertEqual(concierge["component_bindings"][0]["ai_id"], "greenco-concierge-evolution-test")
        self.assertEqual(control["component_bindings"][0]["ai_id"], "greenco-clone-control")
        self.assertNotIn("master_concierge", ROLE_BINDINGS)
        self.assertNotIn("master_control", ROLE_BINDINGS)

    def test_integration_role_has_catalogued_component_but_is_not_runtime_verified(self):
        inventory = build_workforce_inventory([])
        role = next(item for item in inventory["roles"] if item["role_id"] == "integration_deployment")
        self.assertFalse(role["dedicated_component_missing"])
        self.assertEqual(role["component_bindings"][0]["ai_id"], "greenco-integration-deployment-ai")
        self.assertFalse(role["component_bindings"][0]["registered"])
        self.assertFalse(role["component_bindings"][0]["runtime_verified"])

    def test_fresh_registry_heartbeat_is_required_for_runtime_verification(self):
        rows = [{
            "ai_id": "greenco-librarian",
            "availability": "available",
            "signal_fresh": True,
            "last_seen_at": "2026-12-06T17:00:00Z",
        }]
        inventory = build_workforce_inventory(rows)
        role = next(item for item in inventory["roles"] if item["role_id"] == "research_information")
        self.assertTrue(role["component_bindings"][0]["runtime_verified"])

    def test_stale_or_offline_registry_entries_are_not_live(self):
        rows = [{
            "ai_id": "greenco-librarian",
            "availability": "offline",
            "signal_fresh": True,
            "last_seen_at": "2026-12-06T17:00:00Z",
        }]
        inventory = build_workforce_inventory(rows)
        role = next(item for item in inventory["roles"] if item["role_id"] == "research_information")
        self.assertFalse(role["component_bindings"][0]["runtime_verified"])

    def test_unknown_registry_entries_do_not_create_roles(self):
        inventory = build_workforce_inventory([{"ai_id": "made-up-ai", "availability": "available", "signal_fresh": True}])
        self.assertEqual(inventory["role_count"], 9)
        self.assertTrue(all(not role["component_bindings"] or all(
            binding["ai_id"] in ROLE_BINDINGS[role["role_id"]]
            for binding in role["component_bindings"]
        ) for role in inventory["roles"]))


if __name__ == "__main__":
    unittest.main()
