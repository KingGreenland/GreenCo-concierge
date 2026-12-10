import os
import unittest
from unittest.mock import patch

import greenco_conversation_blend as blend


class ConversationBlendKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.response = {"status": "ok", "message": "Baseline response"}

    def test_concierge_uses_shared_librarian_postgres_retrieval(self):
        hits = [{
            "title": "Network Administration",
            "excerpt": "Approved reference excerpt",
            "source": "https://example.gov/networking",
            "publisher": "Example Government",
            "authority_level": "primary",
            "jurisdiction_code": "US",
            "version": "2026",
            "retrieved_at": "2026-12-05T00:00:00+00:00",
            "source_id": "source-1",
            "chunk_id": "chunk-1",
            "score": 9.5,
            "matched_terms": ["network"],
        }]
        retrieval = {
            "results": hits, "result_count": 1,
            "retrieval_mode": "clone_postgres_full_text",
            "knowledge_state": "drawn", "gap_request": None,
            "language_foundation": [{
                "title": "English language foundation", "source": "knowledge/developer/english-language-foundation.md",
                "source_id": "language-1", "chunk_id": "language-chunk", "score": 8.0,
            }],
            "language_foundation_available": True,
        }
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        }), patch("database.matrix_read_only_enabled", return_value=True), patch("greenco_knowledge_client.retrieve_for_agent", return_value=retrieval) as draw:
            result = blend.enrich(
                message="Find the network administration reference",
                conversation=[],
                response=dict(self.response),
            )
        # The conversation layer retrieves for the Concierge and the symbolic
        # reasoner independently retrieves under its own agent identity.
        self.assertEqual(draw.call_count, 2)
        self.assertEqual(draw.call_args_list[0].args[:2], (
            "greenco-concierge-evolution-test", "Find the network administration reference"
        ))
        self.assertEqual(draw.call_args_list[0].kwargs, {"limit": 3, "queue_gaps": True})
        self.assertEqual(draw.call_args_list[1].args[:2], (
            "greenco-reasoning-core", "Find the network administration reference"
        ))
        self.assertEqual(draw.call_args_list[1].kwargs, {"limit": 5, "queue_gaps": False})
        self.assertEqual(len(result["knowledge_sources"]), 2)
        self.assertEqual(result["knowledge_sources"][0]["title"], "English language foundation")
        report = result["intelligence_blend"]
        self.assertEqual(report["knowledge_backend"], "clone_postgres_full_text")
        self.assertTrue(report["knowledge_database_configured"])
        self.assertIn("postgres_knowledge_retrieval", report["active_layers"])
        network_reference = next(ref for ref in report["knowledge_references"] if ref["title"] == "Network Administration")
        self.assertEqual(network_reference["authority_level"], "primary")
        self.assertEqual(report["knowledge_state"], "drawn")
        self.assertTrue(report["language_foundation_available"])
        self.assertEqual(report["language_foundation_references"][0]["title"], "English language foundation")

    def test_default_identity_is_clone_not_master(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(blend._active_concierge_ai_id(), "greenco-concierge-evolution-test")

    def test_matrix_gate_blocks_local_fallback_when_clone_database_is_not_verified(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_MATRIX_ENABLED": "false",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }), patch("greenco_knowledge_client.retrieve_for_agent") as retrieve:
            result = blend.enrich(
                message="Find the developer guide for this project",
                conversation=[],
                response=dict(self.response),
            )
        report = result["intelligence_blend"]
        self.assertEqual(report["knowledge_backend"], "none")
        self.assertFalse(report["knowledge_database_configured"])
        self.assertEqual(report["knowledge_state"], "matrix_access_not_verified")
        self.assertNotIn("local_knowledge_retrieval", report["active_layers"])
        retrieve.assert_not_called()

    def test_substantive_missing_knowledge_queues_nonblocking_librarian_gap(self):
        gap = {"work_order_id": "librarian-gap-1", "status": "queued"}
        retrieval = {
            "results": [], "result_count": 0,
            "retrieval_mode": "clone_postgres_no_matches",
            "knowledge_state": "research_gap_queued", "gap_request": gap,
        }
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        }), patch("database.matrix_read_only_enabled", return_value=True), patch("greenco_knowledge_client.retrieve_for_agent", return_value=retrieval) as draw:
            result = blend.enrich(
                message="Please research and explain the legal requirements for this complex business workflow",
                conversation=[],
                response=dict(self.response),
            )
        self.assertEqual(draw.call_count, 2)
        self.assertEqual(draw.call_args_list[0].kwargs["queue_gaps"], True)
        self.assertEqual(draw.call_args_list[1].kwargs["queue_gaps"], False)
        report = result["intelligence_blend"]
        self.assertEqual(report["knowledge_gap_request"], gap)
        self.assertIn("librarian_research_gap_pipeline", report["active_layers"])
        self.assertEqual(result["message"], "Baseline response")

    def test_librarian_client_failure_does_not_block_baseline_response(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        }), patch("database.matrix_read_only_enabled", return_value=True), patch("greenco_knowledge_client.retrieve_for_agent", side_effect=RuntimeError("unavailable")):
            result = blend.enrich(
                message="Find the developer guide for this project",
                conversation=[],
                response=dict(self.response),
            )
        report = result["intelligence_blend"]
        self.assertEqual(result["message"], "Baseline response")
        self.assertEqual(report["knowledge_state"], "unavailable")
        self.assertIn("librarian_knowledge_retrieval", report["unavailable_layers"])


if __name__ == "__main__":
    unittest.main()
