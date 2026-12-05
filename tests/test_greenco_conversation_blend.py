import unittest
from unittest.mock import patch

import greenco_conversation_blend as blend


class ConversationBlendKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.response = {"status": "ok", "message": "Baseline response"}

    def test_prefers_postgres_catalog_retrieval_when_database_is_configured(self):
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
        with patch("database.database_url", return_value="postgresql://configured"), \
             patch("greenco_knowledge_matrix.search", return_value=hits) as db_search, \
             patch("greenco_knowledge_retrieval.search", side_effect=AssertionError("fallback should not run")):
            result = blend.enrich(
                message="Find the network administration reference",
                conversation=[],
                response=dict(self.response),
            )
        db_search.assert_called_once()
        self.assertEqual(result["knowledge_sources"], hits)
        report = result["intelligence_blend"]
        self.assertEqual(report["knowledge_backend"], "postgres_full_text_catalog")
        self.assertTrue(report["knowledge_database_configured"])
        self.assertIn("postgres_knowledge_retrieval", report["active_layers"])
        self.assertEqual(report["knowledge_references"][0]["authority_level"], "primary")

    def test_uses_local_markdown_fallback_when_database_is_not_configured(self):
        fallback = [{
            "title": "Developer guide",
            "source": "knowledge/developer/README.md",
            "score": 2.0,
            "excerpt": "Local reference",
        }]
        with patch("database.database_url", return_value=""), \
             patch("greenco_knowledge_retrieval.search", return_value=fallback):
            result = blend.enrich(
                message="Find the developer guide for this project",
                conversation=[],
                response=dict(self.response),
            )
        report = result["intelligence_blend"]
        self.assertEqual(report["knowledge_backend"], "checked_in_markdown_fallback")
        self.assertFalse(report["knowledge_database_configured"])
        self.assertIn("local_knowledge_retrieval", report["active_layers"])

    def test_database_failure_falls_back_without_blocking_baseline_response(self):
        fallback = [{
            "title": "Developer guide",
            "source": "knowledge/developer/README.md",
            "score": 2.0,
            "excerpt": "Local reference",
        }]
        with patch("database.database_url", return_value="postgresql://configured"), \
             patch("greenco_knowledge_matrix.search", side_effect=RuntimeError("database unavailable")), \
             patch("greenco_knowledge_retrieval.search", return_value=fallback):
            result = blend.enrich(
                message="Find the developer guide for this project",
                conversation=[],
                response=dict(self.response),
            )
        report = result["intelligence_blend"]
        self.assertEqual(result["message"], "Baseline response")
        self.assertEqual(report["knowledge_backend"], "checked_in_markdown_fallback")
        self.assertIn("postgres_knowledge_retrieval", report["unavailable_layers"])


if __name__ == "__main__":
    unittest.main()
