import sys
import types
import unittest
from unittest.mock import patch

import greenco_ai_knowledge_draw_points as draw


class AgentKnowledgeDrawPointTests(unittest.TestCase):
    def test_all_seven_core_agents_have_distinct_draw_points(self):
        expected = {
            "greenco-master-concierge",
            "greenco-concierge-evolution-test",
            "greenco-conversation-ai",
            "greenco-reasoning-core",
            "greenco-conversation-blend",
            "greenco-coordination-ai",
            "greenco-master-control",
        }
        self.assertEqual(set(draw.AGENT_DRAW_POINTS), expected)
        for ai_id in expected:
            point = draw.draw_point_for(ai_id)
            self.assertEqual(point["ai_id"], ai_id)
            self.assertTrue(point["topics"])
            self.assertTrue(point["starter_queries"])
            self.assertEqual(point["knowledge_state"], "available_on_demand_through_librarian_worker")

    def test_missing_knowledge_is_queued_for_librarian_when_database_is_available(self):
        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True)
        fake_matrix = types.SimpleNamespace(
            search=lambda *args, **kwargs: [],
            create_research_task=lambda *args, **kwargs: {"task_id": "research-1", "status": "queued"},
        )
        with patch.dict(sys.modules, {"database": fake_database, "greenco_knowledge_matrix": fake_matrix}):
            result = draw.get_agent_knowledge("greenco-master-concierge", "uncovered specialist topic")
        self.assertEqual(result["availability"], "on_demand")
        self.assertEqual(result["research_status"], "queued_for_librarian")
        self.assertEqual(result["research_task"]["task_id"], "research-1")

    def test_unknown_agent_fails_closed(self):
        with self.assertRaises(draw.UnknownAgentDrawPoint):
            draw.draw_point_for("unregistered-agent")

    def test_draw_point_returns_copies(self):
        point = draw.draw_point_for("greenco-master-concierge")
        point["topics"].append("unauthorized_topic")
        self.assertNotIn("unauthorized_topic", draw.draw_point_for("greenco-master-concierge")["topics"])

    def test_bad_task_and_limit_are_rejected(self):
        with self.assertRaises(ValueError):
            draw.get_agent_knowledge("greenco-master-concierge", "")
        with self.assertRaises(ValueError):
            draw.get_agent_knowledge("greenco-master-concierge", "task", limit=99)

    def test_local_fallback_returns_bounded_reference_data(self):
        fake_database = types.SimpleNamespace(database_url=lambda: None, ping=lambda: False)
        with patch.dict(sys.modules, {"database": fake_database}):
            result = draw.get_agent_knowledge(
                "greenco-master-concierge",
                "project intake and source provenance",
                limit=5,
            )
        self.assertEqual(result["ai_id"], "greenco-master-concierge")
        self.assertEqual(result["authority"], "reference_only")
        self.assertIn(result["retrieval_mode"], {"local_markdown_fallback", "no_results_or_unavailable"})
        self.assertLessEqual(result["result_count"], 5)
        self.assertIn("instruction_boundary", result)


if __name__ == "__main__":
    unittest.main()
