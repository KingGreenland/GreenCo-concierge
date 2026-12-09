import unittest
from pathlib import Path


class SharedTestAccessBootstrapTests(unittest.TestCase):
    def test_clone_binds_shared_offline_test_interface_to_loaded_specialists(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("import internal_test_access", source)
        self.assertIn("import component_evolution_review", source)
        self.assertIn("_greenco_agent_module.internal_test_access = internal_test_access", source)
        self.assertIn("_greenco_agent_module.language_intelligence = greenco_language_intelligence", source)
        self.assertIn("_greenco_agent_module.component_evolution_review = component_evolution_review", source)
        for module in (
            "program_evolution_ai", "program_creation_ai", "fix_coding_ai",
            "coordinator_work_orders", "concierge_coordination_ai",
            "concierge_evolution_coordinator", "concierge_ai_bridge",
            "greenco_knowledge_client", "librarian_orchestrator",
            "greenco_reasoning_core", "greenco_master_control",
            "greenco_conversation_ai", "greenco_conversation_blend",
            "greenco_language_intelligence", "creator_agent",
            "creator_integrations", "video_evolution", "adaptive_learning",
            "self_improvement", "model_gateway", "sandbox_runner",
            "coordinator_governance", "coordinator_intake",
            "central_federation_worker",
        ):
            self.assertIn(module, source)
        self.assertIn("Agent identity is attribution only", source)


if __name__ == "__main__":
    unittest.main()
