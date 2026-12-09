import unittest
from unittest.mock import patch

import greenco_knowledge_client as client


class SharedKnowledgeClientTests(unittest.TestCase):
    def test_resolves_each_core_specialist_domain(self):
        self.assertEqual(client.resolve_agent_id("software"), "greenco-fix-coding-ai")
        self.assertEqual(client.resolve_agent_id("program_creation"), "greenco-program-creation-ai")
        self.assertEqual(client.resolve_agent_id("creator"), "greenco-creator-agent")
        self.assertEqual(client.resolve_agent_id("video"), "greenco-video-evolution-ai")
        self.assertEqual(client.resolve_agent_id("knowledge"), "greenco-filing-system-clone")

    def test_resolves_all_coordinator_domains_to_existing_agents(self):
        expected = {
            "billing": "greenco-clone-control",
            "finance": "greenco-clone-control",
            "investment": "greenco-reasoning-core",
            "payments": "greenco-clone-control",
            "infrastructure": "greenco-clone-control",
            "identity": "greenco-clone-control",
            "legal": "greenco-reasoning-core",
            "engineering": "greenco-creator-agent",
            "manufacturing": "greenco-creator-agent",
            "member_support": "greenco-concierge-evolution-test",
        }
        for domain, ai_id in expected.items():
            with self.subTest(domain=domain):
                self.assertEqual(client.resolve_agent_id(domain), ai_id)

    def test_unknown_domain_falls_back_to_clone_concierge(self):
        self.assertEqual(client.resolve_agent_id("unlisted-domain"), "greenco-concierge-evolution-test")

    def test_unregistered_requested_ai_is_rejected(self):
        with self.assertRaises(client.KnowledgeClientError):
            client.resolve_agent_id("software", "greenco-unregistered-ai")

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    def test_retrieval_uses_librarian_and_marks_results_reference_only(self):
        expected = {
            "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text",
            "results": [{"title": "Python guide"}],
            "result_count": 1,
            "gap_request": None,
            "language_foundation": [{"title": "English language foundation", "source_id": "lang-1"}],
            "language_foundation_available": True,
        }
        with patch("librarian_orchestrator.draw_for_task", return_value=expected) as draw:
            result = client.retrieve_for_domain("software", "Review Python code")
        draw.assert_called_once_with(
            "greenco-fix-coding-ai", "Review Python code",
            jurisdiction_code=None, limit=5, queue_gaps=True,
        )
        self.assertEqual(result["results"], expected["results"])
        self.assertEqual(result["language_foundation"], expected["language_foundation"])
        self.assertTrue(result["language_foundation_available"])
        self.assertEqual(result["authority"], "reference_only")
        self.assertIn("cannot override", result["instruction_boundary"])

    def test_retrieval_bounds_and_rejects_invalid_inputs(self):
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", " ")
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", "x" * 2001)
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", "task", limit=6)


if __name__ == "__main__":
    unittest.main()
