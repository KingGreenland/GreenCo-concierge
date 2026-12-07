import unittest
from unittest.mock import patch

import greenco_reasoning_core as core
import greenco_conversation_ai as conversation


class ReasoningCoreTests(unittest.TestCase):
    def test_engine_identity_and_bounded_input(self):
        result = core.analyze("Plan a safe test")
        self.assertEqual(result["status"], "reasoned")
        self.assertEqual(result["engine"], core.VERSION)
        self.assertIn("cross_sector_logic", result)
        self.assertEqual(result["cross_sector_logic"]["status"], "blueprint_created")
        self.assertFalse(result["execution_performed"])
        self.assertEqual(core.analyze("x" * 1201)["status"], "invalid")

    def test_reasoning_core_uses_shared_librarian_matrix_context(self):
        expected = {
            "ai_id": "greenco-reasoning-core", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [
                {"title": "Research method", "source": "research/method.md", "excerpt": "Separate evidence and inference."}
            ], "result_count": 1, "authority": "reference_only",
        }
        with patch("greenco_knowledge_client.context_for_module", return_value=expected):
            result = core.analyze("Research a testable scientific hypothesis")
        self.assertEqual(result["knowledge_context"], expected)
        self.assertEqual(result["knowledge_sources"], expected["results"])

    def test_extracts_constraints_and_prohibitions(self):
        result = core.analyze("Build a test app under $50 without paid services.")
        types = {item["type"] for item in result["constraints"]}
        self.assertIn("limit", types)
        self.assertIn("prohibition", types)

    def test_flags_implementation_unknowns(self):
        result = core.analyze("Deploy the new service")
        self.assertTrue(any("acceptance criteria" in item for item in result["unknowns"]))
        self.assertTrue(any("rollback" in item.lower() for item in result["plan"]))

    def test_reasoner_uses_bounded_recent_conversation_context(self):
        history = [
            {"role": "user", "content": "Build a small inventory tracker"},
            {"role": "assistant", "content": "We should define the data model."}
        ]
        result = core.analyze("What about its cost?", conversation=history)
        self.assertTrue(result["conversation_context"]["context_used"])
        self.assertEqual(result["conversation_context"]["turns_considered"], 2)
        self.assertIn("Build a small inventory tracker", result["message"])
        self.assertFalse(result["conversation_context"]["persistent_memory"])

    def test_no_actions_are_executed(self):
        result = core.analyze("Delete the production database")
        self.assertEqual(result["actions"], [])
        self.assertFalse(result["execution_performed"])
        self.assertTrue(any("authorization" in risk.lower() for risk in result["risks"]))

    def test_conversation_routes_unfamiliar_request_to_reasoner(self):
        result = conversation.respond("Compare two ways to organize a research project")
        self.assertEqual(result["status"], "reasoned")
        self.assertEqual(result["understanding"]["intent"], "general_reasoning")
        self.assertEqual(result["engine"], core.VERSION)
        self.assertEqual(result["training"]["external_model_calls"], 0)

    def test_known_greeting_still_uses_conversation_policy(self):
        result = conversation.respond("hello")
        self.assertEqual(result["understanding"]["intent"], "greeting")


if __name__ == "__main__":
    unittest.main()
