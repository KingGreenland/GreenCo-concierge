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
                               "GREENCO_CLONE_MATRIX_ENABLED": "false",
                               "GREENCO_CLONE_MATRIX_ISOLATED": "false"})
    @patch("greenco_knowledge_client.retrieve_for_agent")
    @patch("greenco_knowledge_retrieval.search", return_value=[{
        "title": "English Language Foundation",
        "source": "knowledge/developer/english-language-foundation.md",
        "score": 4.5,
        "matched_terms": ["writing"],
        "excerpt": "Use clear English and preserve the author's meaning.",
    }])
    def test_clone_uses_bundled_read_only_knowledge_when_matrix_is_gated(self, local_search, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Improve clear English writing"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["retrieval_mode"], "bundled_local_reference")
        self.assertEqual(result["authority"], "reference_only")
        self.assertTrue(result["english_language_volume_available"])
        self.assertEqual(result["knowledge_write_state"]["status"], "blocked")
        self.assertFalse(result["knowledge_write_state"]["proposal_submission_available"])
        self.assertEqual(result["matrix_state"], "not_verified_database_write_gate_closed")
        local_search.assert_called_once_with("Improve clear English writing", limit=5)
        retrieve.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
                               "GREENCO_CLONE_MATRIX_ENABLED": "false",
                               "GREENCO_CLONE_MATRIX_ISOLATED": "false"})
    @patch("greenco_knowledge_client.retrieve_for_agent")
    @patch("greenco_knowledge_retrieval.search", return_value=[{
        "title": "English Language Foundation",
        "source": "knowledge/developer/english-language-foundation.md",
        "score": 4.5,
        "matched_terms": ["language"],
        "excerpt": "Preserve meaning, names, numbers, dates, and constraints.",
    }])
    def test_all_registered_clone_agents_can_read_bundled_language_reference(self, local_search, retrieve):
        from greenco_agent_tester import SERVICE_TESTER_PROFILES

        for ai_id in SERVICE_TESTER_PROFILES:
            with self.subTest(ai_id=ai_id):
                result = greenco_agent_knowledge.draw_for_agent(
                    ai_id, "Read and write clear English"
                )
                self.assertEqual(result["knowledge_state"], "available")
                self.assertEqual(result["retrieval_mode"], "bundled_local_reference")
                self.assertTrue(result["english_language_volume_available"])
                self.assertEqual(result["knowledge_write_state"]["status"], "blocked")
        self.assertEqual(local_search.call_count, len(SERVICE_TESTER_PROFILES))
        retrieve.assert_not_called()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
                               "GREENCO_CLONE_MATRIX_ENABLED": "true",
                               "GREENCO_CLONE_MATRIX_ISOLATED": "true"})
    @patch("database.matrix_read_only_enabled", return_value=True)
    @patch("greenco_knowledge_client.retrieve_for_agent", side_effect=RuntimeError("reader role rejected"))
    @patch("greenco_knowledge_retrieval.search", return_value=[{
        "title": "English Language Foundation",
        "source": "knowledge/developer/english-language-foundation.md",
        "score": 4.5,
        "matched_terms": ["english"],
        "excerpt": "Preserve meaning and constraints.",
    }])
    def test_unsafe_or_unavailable_matrix_reader_falls_back_to_local_reference(self, local_search, retrieve, matrix_reader):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Write clear English instructions"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["retrieval_mode"], "bundled_local_reference")
        self.assertEqual(result["matrix_state"], "read_only_matrix_unavailable")
        self.assertEqual(result["matrix_error_code"], "RuntimeError")
        self.assertEqual(result["knowledge_write_state"]["status"], "blocked")
        local_search.assert_called_once()
        retrieve.assert_called_once()

    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
                               "GREENCO_CLONE_MATRIX_ENABLED": "true",
                               "GREENCO_CLONE_MATRIX_ISOLATED": "true"})
    @patch("database.matrix_read_only_enabled", return_value=True)
    @patch("greenco_knowledge_client.retrieve_for_agent", return_value=SAMPLE_CONTEXT)
    def test_enabled_clone_uses_role_aware_client_without_automatic_gap_flood(self, retrieve, matrix_reader):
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


    @patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
                               "GREENCO_CLONE_MATRIX_ENABLED": "false",
                               "GREENCO_CLONE_MATRIX_ISOLATED": "false"})
    def test_all_registered_agents_can_retrieve_site_wide_capability_coverage(self):
        from greenco_agent_tester import SERVICE_TESTER_PROFILES

        query = (
            "site-wide capability coverage user workspace tenant isolation "
            "commerce payments engineering research production backup restore"
        )
        for ai_id in SERVICE_TESTER_PROFILES:
            with self.subTest(ai_id=ai_id):
                result = greenco_agent_knowledge.draw_for_agent(ai_id, query)
                self.assertEqual(result["knowledge_state"], "available")
                self.assertEqual(result["retrieval_mode"], "bundled_local_reference")
                self.assertEqual(result["authority"], "reference_only")
                self.assertTrue(any(
                    item.get("source") == "knowledge/developer/site-wide-capability-coverage.md"
                    for item in result.get("results", [])
                ))
                self.assertEqual(result["knowledge_write_state"]["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
