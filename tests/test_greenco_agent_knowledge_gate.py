import unittest
from unittest.mock import patch

import greenco_agent_knowledge


class SharedAgentKnowledgeGateTests(unittest.TestCase):
    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "false",
    })
    @patch("greenco_knowledge_client.retrieve_for_agent")
    def test_clone_matrix_access_stays_closed_until_gate_enabled(self, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a modular application"
        )
        self.assertEqual(result["knowledge_state"], "matrix_access_not_verified")
        self.assertEqual(result["result_count"], 0)
        retrieve.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
    })
    @patch("greenco_knowledge_client.retrieve_for_agent", return_value={
        "ai_id": "greenco-program-creation-ai",
        "knowledge_state": "available",
        "results": [{"title": "Software architecture"}],
        "result_count": 1,
        "authority": "reference_only",
    })
    def test_enabled_clone_matrix_uses_shared_agent_identity_client(self, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a modular application"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["ai_id"], "greenco-program-creation-ai")
        self.assertEqual(result["result_count"], 1)
        self.assertEqual(result["authority"], "reference_only")
        retrieve.assert_called_once_with(
            "greenco-program-creation-ai", "Design a modular application",
            limit=5, queue_gaps=False,
        )


if __name__ == "__main__":
    unittest.main()
