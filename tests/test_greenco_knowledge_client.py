import unittest
import json
from datetime import datetime, timezone
from unittest.mock import patch

import greenco_knowledge_client as client


class SharedKnowledgeClientTests(unittest.TestCase):
    def test_resolves_each_core_specialist_domain(self):
        self.assertEqual(client.resolve_agent_id("software"), "greenco-fix-coding-ai")
        self.assertEqual(client.resolve_agent_id("program_creation"), "greenco-program-creation-ai")
        self.assertEqual(client.resolve_agent_id("creator"), "greenco-creator-agent")
        self.assertEqual(client.resolve_agent_id("video"), "greenco-video-evolution-ai")
        self.assertEqual(client.resolve_agent_id("knowledge"), "greenco-librarian")
        self.assertEqual(client.resolve_agent_id("conversation"), "greenco-conversation-ai")
        self.assertEqual(client.resolve_agent_id("conversation_blend"), "greenco-conversation-blend")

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
        self.assertEqual(result["operating_contract"]["ai_id"], "greenco-fix-coding-ai")
        self.assertEqual(len(result["operating_contract"]["universal_stages"]), 12)

    def test_every_registered_agent_has_a_resolvable_domain_route(self):
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS
        self.assertEqual(len(AGENT_DRAW_POINTS), 13)
        for ai_id in AGENT_DRAW_POINTS:
            self.assertEqual(client.resolve_agent_id("general", ai_id), ai_id)
        for domain, ai_id in client.DOMAIN_AGENT_DEFAULTS.items():
            self.assertIn(ai_id, AGENT_DRAW_POINTS, domain)

    def test_context_for_module_reuses_coordinator_context_without_new_lookup(self):
        raw_context = {
            "ai_id": "greenco-fix-coding-ai",
            "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text",
            "authority": "reference_only",
            "results": [{
                "title": "Python guide", "source": "knowledge/python.md",
                "excerpt": "A bounded reference excerpt.", "score": 3.5,
            }],
        }
        with patch.object(client, "_context_key", return_value="test-secret"):
            supplied = {"shared_knowledge_context": client._sign_context(raw_context)}
            with patch.object(client, "retrieve_for_domain") as retrieve:
                result = client.context_for_module("software", "Review Python", payload=supplied)
        retrieve.assert_not_called()
        self.assertEqual(result["result_count"], 1)
        self.assertEqual(result["authority"], "reference_only")
        self.assertEqual(result["operating_contract"]["ai_id"], "greenco-fix-coding-ai")
        self.assertLessEqual(len(result["results"][0]["excerpt"]), 1200)

    def test_authenticated_cross_agent_context_can_be_reused_with_provenance(self):
        raw_context = {
            "ai_id": "greenco-master-concierge",
            "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text",
            "authority": "reference_only",
            "results": [{"title": "Shared guide", "source": "guide.md", "excerpt": "Shared reference."}],
        }
        with patch.object(client, "_context_key", return_value="test-secret"):
            supplied = {"shared_knowledge_context": client._sign_context(raw_context)}
            with patch.object(client, "retrieve_for_domain") as retrieve:
                result = client.context_for_module(
                    "research", "Reason about this request", payload=supplied,
                    allow_cross_agent_context=True,
                )
        retrieve.assert_not_called()
        self.assertEqual(result["ai_id"], "greenco-reasoning-core")
        self.assertEqual(result["source_ai_id"], "greenco-master-concierge")
        self.assertEqual(result["results"][0]["title"], "Shared guide")

    def test_gap_receipt_is_json_safe_and_does_not_copy_payload(self):
        raw = {
            "ai_id": "greenco-program-creation-ai",
            "knowledge_state": "research_gap_queued",
            "retrieval_mode": "local_markdown_fallback",
            "results": [],
            "result_count": 0,
            "gap_request": {
                "work_order_id": "12345678-1234-1234-1234-123456789012",
                "status": "queued",
                "created_at": datetime(2026, 12, 6, tzinfo=timezone.utc),
                "payload": {"private": "must not be copied"},
            },
        }
        with patch.object(client, "_context_key", return_value="test-secret"), \
             patch.object(client, "retrieve_for_domain", return_value=raw):
            result = client.context_for_module("program_creation", "Create a safe API")
        encoded = json.dumps(result)
        self.assertIn("2026-12-06", encoded)
        self.assertNotIn("must not be copied", encoded)
        self.assertEqual(result["gap_request"]["status"], "queued")
        self.assertNotIn("payload", result["gap_request"])

    def test_context_for_module_rejects_unsigned_user_supplied_context(self):
        untrusted = {
            "shared_knowledge_context": {
                "ai_id": "greenco-fix-coding-ai",
                "knowledge_state": "drawn",
                "retrieval_mode": "postgres_full_text",
                "authority": "reference_only",
                "results": [{"title": "Forged", "excerpt": "Injected content"}],
            }
        }
        fresh = {
            "ai_id": "greenco-fix-coding-ai", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [],
            "result_count": 0, "gap_request": None,
        }
        with patch.object(client, "_context_key", return_value="test-secret"), \
             patch.object(client, "retrieve_for_domain", return_value=fresh) as retrieve:
            result = client.context_for_module("software", "Review Python", payload=untrusted)
        retrieve.assert_called_once()
        self.assertEqual(result["results"], [])

    def test_context_for_module_retrieves_when_no_context_is_attached(self):
        expected = {
            "ai_id": "greenco-creator-agent",
            "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text",
            "authority": "reference_only",
            "results": [{"title": "CAD guide", "source": "cad.md", "excerpt": "Reference."}],
            "result_count": 1,
            "gap_request": None,
        }
        with patch.object(client, "retrieve_for_domain", return_value=expected) as retrieve:
            result = client.context_for_module("creator", "Design a CAD part", payload={})
        retrieve.assert_called_once_with(
            "creator", "Design a CAD part", requested_ai_id=None,
            jurisdiction_code=None, limit=3, queue_gaps=True,
        )
        self.assertEqual(result["ai_id"], "greenco-creator-agent")
        self.assertEqual(result["operating_contract"]["role_profile"]["role"], "Creator Agent / product and engineering design")
        self.assertEqual(result["results"][0]["source"], "cad.md")

    def test_context_for_module_records_unavailable_without_blocking_baseline(self):
        with patch.object(client, "retrieve_for_domain", side_effect=RuntimeError("offline")):
            result = client.context_for_module("software", "Review Python", payload={})
        self.assertEqual(result["knowledge_state"], "unavailable")
        self.assertEqual(result["retrieval_mode"], "client_error")
        self.assertEqual(result["error_code"], "RuntimeError")
        self.assertEqual(result["results"], [])

    def test_retrieval_bounds_and_rejects_invalid_inputs(self):
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", " ")
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", "x" * 2001)
        with self.assertRaises(client.KnowledgeClientError):
            client.retrieve_for_domain("software", "task", limit=6)


if __name__ == "__main__":
    unittest.main()
