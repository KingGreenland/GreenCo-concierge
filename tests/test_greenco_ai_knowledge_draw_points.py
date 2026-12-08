import sys
import types
import unittest
from unittest.mock import patch

import greenco_ai_knowledge_draw_points as draw


class AgentKnowledgeDrawPointTests(unittest.TestCase):
    def test_all_thirteen_clone_agents_have_distinct_draw_points(self):
        expected = {
            "greenco-concierge-evolution-test",
            "greenco-conversation-ai",
            "greenco-reasoning-core",
            "greenco-conversation-blend",
            "greenco-coordination-ai",
            "greenco-master-control",
            "greenco-program-evolution-ai",
            "greenco-fix-coding-ai",
            "greenco-program-creation-ai",
            "greenco-librarian",
            "greenco-creator-agent",
            "greenco-video-evolution-ai",
            "greenco-integration-deployment-ai",
        }
        self.assertEqual(set(draw.AGENT_DRAW_POINTS), expected)
        for ai_id in expected:
            point = draw.draw_point_for(ai_id)
            self.assertEqual(point["ai_id"], ai_id)
            self.assertTrue(point["topics"])
            self.assertTrue(point["starter_queries"])

    def test_unknown_agent_fails_closed(self):
        with self.assertRaises(draw.UnknownAgentDrawPoint):
            draw.draw_point_for("unregistered-agent")

    def test_draw_point_returns_copies(self):
        point = draw.draw_point_for("greenco-concierge-evolution-test")
        point["topics"].append("unauthorized_topic")
        self.assertNotIn("unauthorized_topic", draw.draw_point_for("greenco-concierge-evolution-test")["topics"])

    def test_bad_task_and_limit_are_rejected(self):
        with self.assertRaises(ValueError):
            draw.get_agent_knowledge("greenco-concierge-evolution-test", "")
        with self.assertRaises(ValueError):
            draw.get_agent_knowledge("greenco-concierge-evolution-test", "task", limit=99)

    def test_backend_failures_are_reported_without_fabricating_empty_success(self):
        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True)
        fake_matrix = types.SimpleNamespace(search=lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("db unavailable")))
        fake_local = types.SimpleNamespace(search=lambda *args, **kwargs: (_ for _ in ()).throw(OSError("library unavailable")))
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
            "greenco_knowledge_retrieval": fake_local,
        }):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test", "project intake and source provenance"
            )
        self.assertEqual(result["retrieval_mode"], "unavailable")
        self.assertEqual(result["retrieval_diagnostics"]["postgres_error_code"], "RuntimeError")
        self.assertEqual(result["retrieval_diagnostics"]["local_error_code"], "OSError")
        self.assertEqual(result["result_count"], 0)

    def test_postgres_retry_uses_tokenized_queries_without_name_error(self):
        calls = {"count": 0}

        def search(query, *args, **kwargs):
            calls["count"] += 1
            if calls["count"] >= 4:
                return [{"source": "matrix", "title": "Verified PostgreSQL result",
                         "excerpt": "bounded reference excerpt"}]
            return []

        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True)
        fake_matrix = types.SimpleNamespace(search=search)
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
        }):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test", "deployment observability and reliability"
            )
        self.assertEqual(result["retrieval_mode"], "postgres_full_text")
        self.assertTrue(result["retrieval_diagnostics"]["postgres_succeeded"])
        self.assertIsNone(result["retrieval_diagnostics"]["postgres_error_code"])
        self.assertEqual(result["result_count"], 1)

    def test_successful_empty_local_search_is_a_real_knowledge_gap(self):
        fake_database = types.SimpleNamespace(database_url=lambda: None, ping=lambda: False)
        fake_local = types.SimpleNamespace(search=lambda *args, **kwargs: [])
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_retrieval": fake_local,
        }):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test", "project intake and source provenance"
            )
        self.assertEqual(result["retrieval_mode"], "no_matches")
        self.assertTrue(result["retrieval_diagnostics"]["local_succeeded"])

    def test_local_fallback_returns_bounded_reference_data(self):
        fake_database = types.SimpleNamespace(database_url=lambda: None, ping=lambda: False)
        with patch.dict(sys.modules, {"database": fake_database}):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test",
                "project intake and source provenance",
                limit=5,
            )
        self.assertEqual(result["ai_id"], "greenco-concierge-evolution-test")
        self.assertEqual(result["authority"], "reference_only")
        self.assertIn(result["retrieval_mode"], {"local_markdown_fallback", "no_matches"})
        self.assertLessEqual(result["result_count"], 5)
        self.assertIn("instruction_boundary", result)


if __name__ == "__main__":
    unittest.main()
