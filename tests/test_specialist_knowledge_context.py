import unittest
from unittest.mock import patch

import creator_agent
import fix_coding_ai
import greenco_agent_knowledge
import greenco_reasoning_core
import integration_deployment_ai
import program_creation_ai
import video_evolution


SAMPLE_CONTEXT = {
    "ai_id": "test-specialist",
    "knowledge_state": "available",
    "retrieval_mode": "synthetic_test",
    "results": [{"title": "Reference-only test source", "source_id": "fixture"}],
    "result_count": 1,
    "authority": "reference_only",
}


class SharedKnowledgeContextTests(unittest.TestCase):
    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
                               "GREENCO_CLONE_MATRIX_ENABLED": "false"})
    @patch("greenco_knowledge_client.retrieve_for_agent")
    def test_clone_matrix_gate_fails_closed_before_retrieval(self, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a program"
        )
        self.assertEqual(result["knowledge_state"], "matrix_access_not_verified")
        self.assertEqual(result["authority"], "reference_only")
        retrieve.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
                               "GREENCO_CLONE_MATRIX_ENABLED": "true",
                               "GREENCO_CLONE_MATRIX_ISOLATED": "true"})
    @patch("greenco_knowledge_client.retrieve_for_agent", return_value=SAMPLE_CONTEXT)
    def test_enabled_clone_uses_role_aware_client_without_automatic_gap_flood(self, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a program"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["authority"], "reference_only")
        retrieve.assert_called_once_with(
            "greenco-program-creation-ai", "Design a program", limit=5, queue_gaps=False
        )

    @patch("greenco_agent_knowledge.draw_for_agent", return_value=SAMPLE_CONTEXT)
    def test_reasoning_and_program_creation_receive_shared_knowledge(self, draw):
        reasoning = greenco_reasoning_core.analyze("Design and test a small web application.")
        plan = program_creation_ai.create_program_plan({
            "title": "Small web application",
            "description": "Create a small web application for organizing project notes.",
        })
        self.assertEqual(reasoning["shared_knowledge_context"]["knowledge_state"], "available")
        self.assertEqual(plan.knowledge_context["knowledge_state"], "available")

    @patch("greenco_agent_knowledge.draw_for_agent", return_value=SAMPLE_CONTEXT)
    def test_coding_creator_video_and_integration_receive_shared_knowledge(self, draw):
        review = fix_coding_ai.review_source({
            "title": "Example", "language": "python", "source": "print('hello')\n",
            "file_manifest": ["main.py"], "project_context": "Small isolated example",
        })
        creator = creator_agent.create_creator_plan({
            "title": "Simple enclosure", "description": "Design a small protective enclosure.",
            "mode": "from_scratch",
        })
        video = video_evolution.create_video_project("Create a short educational explainer.")
        integration = integration_deployment_ai.handle_job({
            "work_order_id": "test-order",
            "payload": {"operation": "validate_component_contracts", "components": [{
                "component_id": "test-component", "version": "1.0",
                "interface": "read-only test interface", "capabilities": ["test"],
                "evidence_ref": "synthetic:test",
            }]},
        })
        self.assertEqual(review["shared_knowledge_context"]["knowledge_state"], "available")
        self.assertEqual(creator.knowledge_context["knowledge_state"], "available")
        self.assertEqual(video["shared_knowledge_context"]["knowledge_state"], "available")
        self.assertEqual(integration["shared_knowledge_context"]["knowledge_state"], "available")
        self.assertEqual(draw.call_count, 4)


if __name__ == "__main__":
    unittest.main()
