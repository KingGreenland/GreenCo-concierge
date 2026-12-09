import unittest
from pathlib import Path


class SharedTestAccessBootstrapTests(unittest.TestCase):
    def test_clone_binds_shared_offline_test_interface_to_loaded_specialists(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("import internal_test_access", source)
        self.assertIn("_greenco_agent_module.internal_test_access = internal_test_access", source)
        for module in (
            "program_evolution_ai", "program_creation_ai", "fix_coding_ai",
            "coordinator_work_orders", "concierge_coordination_ai",
            "concierge_evolution_coordinator", "concierge_ai_bridge",\n            "greenco_knowledge_client", "librarian_orchestrator",\n            "greenco_reasoning_core", "greenco_master_control",\n            "greenco_conversation_ai", "greenco_conversation_blend",\n            "greenco_language_intelligence",
        ):
            self.assertIn(module, source)
        self.assertIn("Agent identity is attribution only", source)


if __name__ == "__main__":
    unittest.main()
