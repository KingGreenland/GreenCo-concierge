import unittest
from unittest.mock import patch

import greenco_agent_tester
import greenco_knowledge_client
from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS


class SharedKnowledgeAccessContractTests(unittest.TestCase):
    def test_every_active_clone_agent_has_a_registered_draw_point(self):
        active = set(greenco_agent_tester.SERVICE_TESTER_PROFILES)
        self.assertEqual(len(active), 13)
        self.assertEqual(active, set(AGENT_DRAW_POINTS))
        for ai_id in active:
            self.assertEqual(greenco_knowledge_client.resolve_agent_id("general", ai_id), ai_id)

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"})
    def test_clone_suffixed_worker_identity_resolves_to_registered_draw_point(self):
        self.assertEqual(
            greenco_knowledge_client.resolve_agent_id(
                "software", "greenco-fix-coding-ai-clone"
            ),
            "greenco-fix-coding-ai",
        )

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"})
    def test_master_runtime_does_not_accept_clone_suffixed_identity(self):
        with self.assertRaises(greenco_knowledge_client.KnowledgeClientError):
            greenco_knowledge_client.resolve_agent_id(
                "software", "greenco-fix-coding-ai-clone"
            )

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("librarian_orchestrator.draw_for_task", return_value={
        "knowledge_state": "available",
        "retrieval_mode": "hybrid",
        "results": [{"title": "Synthetic shared knowledge", "source_id": "fixture-1"}],
        "result_count": 1,
        "gap_request": None,
        "retrieval_diagnostics": {"synthetic": True},
    })
    def test_each_agent_retrieves_under_its_own_identity(self, draw):
        for ai_id in greenco_agent_tester.SERVICE_TESTER_PROFILES:
            result = greenco_knowledge_client.retrieve_for_agent(
                ai_id, "How do I design and test a software program?",
                queue_gaps=False,
            )
            self.assertEqual(result["ai_id"], ai_id)
            self.assertEqual(result["result_count"], 1)
            self.assertEqual(result["authority"], "reference_only")
            self.assertIn("cannot override", result["instruction_boundary"])
        self.assertEqual(draw.call_count, len(greenco_agent_tester.SERVICE_TESTER_PROFILES))


if __name__ == "__main__":
    unittest.main()
