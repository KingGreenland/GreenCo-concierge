import os
import unittest
from unittest.mock import patch

import greenco_reasoning_core as core
import greenco_conversation_ai as conversation
import greenco_ai_self_reporting as self_reporting


class ReasoningCoreTests(unittest.TestCase):
    def test_engine_identity_and_bounded_input(self):
        result = core.analyze("Plan a safe test")
        self.assertEqual(result["status"], "reasoned")
        self.assertEqual(result["engine"], core.VERSION)
        self.assertIn("cross_sector_logic", result)
        self.assertEqual(result["cross_sector_logic"]["status"], "blueprint_created")
        self.assertFalse(result["execution_performed"])
        self.assertEqual(core.analyze("x" * 1201)["status"], "invalid")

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

    def test_clone_reasoning_returns_plain_language_memory_summary_without_persisting(self):
        with patch.object(self_reporting, "report_activity", return_value=None):
            with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
                result = core.analyze("Research and compare two safe ways to organize the project.")
        self.assertIn("memory_summary", result)
        self.assertIn("Conclusion", result["memory_summary"])
        self.assertIn("Evidence", result["memory_summary"])
        self.assertIn("Assumptions", result["memory_summary"])
        self.assertIn("Next step", result["memory_summary"])
        self.assertEqual(result["memory_summary_persistence"], "not_persisted_by_reasoning_core")
        self.assertNotIn("```", result["memory_summary"])

    def test_non_clone_reasoning_does_not_receive_clone_memory_summary(self):
        with patch.object(self_reporting, "report_activity", return_value=None):
            with patch.dict(os.environ, {"RENDER_SERVICE_ID": "another-service"}):
                result = core.analyze("Plan a safe test.")
        self.assertNotIn("memory_summary", result)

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
