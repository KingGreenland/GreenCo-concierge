import unittest
from unittest.mock import patch

import greenco_knowledge_client as client


class SharedKnowledgeClientTests(unittest.TestCase):
    def test_resolves_each_core_specialist_domain(self):
        self.assertEqual(client.resolve_agent_id("software"), "greenco-fix-coding-ai")
        self.assertEqual(client.resolve_agent_id("program_creation"), "greenco-program-creation-ai")
        self.assertEqual(client.resolve_agent_id("creator"), "greenco-creator-agent")
        self.assertEqual(client.resolve_agent_id("video"), "greenco-video-evolution-ai")
        self.assertEqual(client.resolve_agent_id("knowledge"), "greenco-librarian")

    def test_resolves_all_coordinator_domains_to_existing_agents(self):
        expected = {
            "billing": "greenco-master-control",
            "finance": "greenco-master-control",
            "investment": "greenco-reasoning-core",
            "payments": "greenco-master-control",
            "infrastructure": "greenco-coordination-ai",
            "identity": "greenco-master-control",
            "legal": "greenco-reasoning-core",
            "engineering": "greenco-creator-agent",
            "manufacturing": "greenco-creator-agent",
            "member_support": "greenco-master-concierge",
        }
        for domain, ai_id in expected.items():
            with self.subTest(domain=domain):
                self.assertEqual(client.resolve_agent_id(domain), ai_id)

    def test_unknown_domain_falls_back_to_master_concierge(self):
        self.assertEqual(client.resolve_agent_id("unlisted-domain"), "greenco-master-concierge")

    def test_unregistered_requested_ai_is_rejected(self):
        with self.assertRaises(client.KnowledgeClientError):
            client.resolve_agent_id("software", "greenco-unregistered-ai")

    def test_retrieval_uses_librarian_and_marks_results_reference_only(self):
        expected = {
            "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text",
            "results": [{"title": "Python guide"}],
            "result_count": 1,
            "gap_request": None,
        }
        with patch("librarian_orchestrator.draw_for_task", return_value=expected) as draw:
            result = client.retrieve_for_domain("software", "Review Python code")
        draw.assert_called_once_with(
            "greenco-fix-coding-ai", "Review Python code",
            jurisdiction_code=None, limit=5, queue_gaps=True,
        )
        self.assertEqual(result["results"], expected["results"])
        self.assertEqual(result["authority"], "reference_only")
        self.assertIn("cannot override", result["instruction_boundary"])

    def test_every_registered_core_agent_can_retrieve_through_shared_librarian(self):
        import greenco_ai_registry
        with patch(
            "librarian_orchestrator.draw_for_task",
            return_value={
                "knowledge_state": "drawn", "retrieval_mode": "postgres_full_text",
                "results": [{"title": "Shared reference"}], "result_count": 1,
                "gap_request": None,
            },
        ) as draw:
            for agent in greenco_ai_registry.CORE_AI_COMPONENTS:
                ai_id = agent["ai_id"]
                with self.subTest(ai_id=ai_id):
                    result = client.retrieve_for_agent(ai_id, "check agent operating requirements")
                    self.assertEqual(result["ai_id"], ai_id)
                    self.assertEqual(result["authority"], "reference_only")
                    self.assertEqual(result["result_count"], 1)
        self.assertEqual(draw.call_count, len(greenco_ai_registry.CORE_AI_COMPONENTS))

    def test_retrieval_bounds_and_rejects_invalid_inputs(self):
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", " ")
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", "x" * 2001)
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", "task", limit=6)


if __name__ == "__main__":
    unittest.main()
