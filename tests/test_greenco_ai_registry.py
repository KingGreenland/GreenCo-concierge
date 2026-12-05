import unittest
from unittest.mock import patch

import greenco_ai_registry as registry


class GreenCoAIRegistryValidationTests(unittest.TestCase):
    def test_rejects_invalid_ai_identifier(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.register_ai({
                "ai_id": "not a valid id",
                "name": "Test AI",
                "role": "Test role",
            })

    def test_rejects_unknown_availability_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.update_availability("test-ai", "running")

    def test_rejects_duplicate_capabilities(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.register_ai({
                "ai_id": "test-ai",
                "name": "Test AI",
                "role": "Test role",
                "capabilities": ["research", "research"],
            })

    def test_rejects_unbounded_list_limit(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.list_ais(limit=501)

    def test_rejects_invalid_event_limit(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.list_events(limit=0)

    def test_core_inventory_is_seeded_as_unverified_components(self):
        ids = {item["ai_id"] for item in registry.CORE_AI_COMPONENTS}
        self.assertIn("greenco-master-concierge", ids)
        self.assertIn("greenco-concierge-evolution-test", ids)
        self.assertIn("greenco-master-control", ids)
        self.assertIn("greenco-coordination-ai", ids)
        self.assertIn("greenco-conversation-ai", ids)
        self.assertEqual(len(registry.CORE_AI_COMPONENTS), 7)
        self.assertTrue(all(item["module_ref"] for item in registry.CORE_AI_COMPONENTS))

    def test_self_report_rejects_unknown_operational_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.report_self_status("test-ai", {
                "operational_state": "running",
                "evolution_state": "new",
                "implementation_state": "functional",
            })

    def test_self_report_rejects_unknown_evolution_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.report_self_status("test-ai", {
                "operational_state": "idle",
                "evolution_state": "learning",
                "implementation_state": "functional",
            })

    def test_self_report_rejects_unknown_implementation_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.report_self_status("test-ai", {
                "operational_state": "idle",
                "evolution_state": "new",
                "implementation_state": "imaginary",
            })

    def test_availability_states_are_explicit_and_conservative(self):
        self.assertEqual(
            registry.AVAILABILITY_STATES,
            {"unknown", "available", "busy", "offline", "degraded", "restricted"},
        )
        self.assertEqual(registry.VERSION, "greenco-ai-registry/0.1.0")


if __name__ == "__main__":
    unittest.main()
