import os
import sys
import types
import unittest
from unittest.mock import patch

import greenco_ai_knowledge_draw_points as draw
from greenco_agent_tester import SERVICE_TESTER_PROFILES

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


class AgentKnowledgeDrawPointTests(unittest.TestCase):
    def test_all_thirteen_clone_agents_have_distinct_draw_points(self):
        expected = set(SERVICE_TESTER_PROFILES)
        self.assertEqual(len(expected), 13)
        self.assertEqual(set(draw.AGENT_DRAW_POINTS), expected)
        for ai_id in expected:
            point = draw.draw_point_for(ai_id)
            self.assertEqual(point["ai_id"], ai_id)
            self.assertIn("writing_communication", point["topics"])
            self.assertTrue(point["starter_queries"])

    def test_unknown_agent_fails_closed(self):
        with self.assertRaises(draw.UnknownAgentDrawPoint):
            draw.draw_point_for("unregistered-agent")

    def test_draw_point_returns_copies(self):
        point = draw.draw_point_for("greenco-concierge-evolution-test")
        point["topics"].append("unauthorized_topic")
        self.assertNotIn(
            "unauthorized_topic",
            draw.draw_point_for("greenco-concierge-evolution-test")["topics"],
        )

    def test_bad_task_and_limit_are_rejected(self):
        with self.assertRaises(ValueError):
            draw.get_agent_knowledge("greenco-concierge-evolution-test", "")
        with self.assertRaises(ValueError):
            draw.get_agent_knowledge("greenco-concierge-evolution-test", "task", limit=99)

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    def test_backend_failures_are_reported_without_fabricating_empty_success(self):
        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True, database_writes_enabled=lambda: False, matrix_read_only_enabled=lambda: True)
        fake_matrix = types.SimpleNamespace(
            search=lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("db unavailable"))
        )
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
        }):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test", "project intake and source provenance"
            )
        self.assertEqual(result["retrieval_mode"], "unavailable")
        self.assertEqual(result["retrieval_diagnostics"]["postgres_error_code"], "RuntimeError")
        self.assertEqual(
            result["retrieval_diagnostics"]["filesystem_fallback"],
            "disabled_database_is_source_of_truth",
        )
        self.assertEqual(result["result_count"], 0)
        self.assertFalse(result["language_foundation_available"])

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    def test_postgres_retry_uses_tokenized_queries_without_name_error(self):
        calls = {"count": 0}

        def search(query, *args, **kwargs):
            calls["count"] += 1
            if calls["count"] >= 4:
                return [{
                    "source": "matrix", "title": "Verified PostgreSQL result",
                    "excerpt": "bounded reference excerpt",
                }]
            return []

        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True, database_writes_enabled=lambda: False, matrix_read_only_enabled=lambda: True)
        fake_matrix = types.SimpleNamespace(search=search)
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
        }):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test", "deployment observability and reliability"
            )
        self.assertEqual(result["retrieval_mode"], "clone_postgres_full_text")
        self.assertTrue(result["retrieval_diagnostics"]["postgres_succeeded"])
        self.assertIsNone(result["retrieval_diagnostics"]["postgres_error_code"])
        self.assertEqual(result["result_count"], 1)

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    def test_successful_empty_matrix_search_is_a_real_knowledge_gap(self):
        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True, database_writes_enabled=lambda: False, matrix_read_only_enabled=lambda: True)
        fake_matrix = types.SimpleNamespace(search=lambda *args, **kwargs: [])
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
        }):
            result = draw.get_agent_knowledge(
                "greenco-concierge-evolution-test", "project intake and source provenance"
            )
        self.assertEqual(result["retrieval_mode"], "clone_postgres_no_matches")
        self.assertTrue(result["retrieval_diagnostics"]["postgres_succeeded"])
        self.assertEqual(result["result_count"], 0)
        self.assertEqual(
            result["retrieval_diagnostics"]["filesystem_fallback"],
            "disabled_database_is_source_of_truth",
        )

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    def test_all_thirteen_agents_receive_shared_language_foundation(self):
        titles = [
            "english language foundation",
            "english vocabulary starter glossary",
            "english slang and idiom starter guide",
            "vocabulary writing and communication foundations",
            "matrix language intelligence and adaptation service",
            "english language volume 1",
        ]
        language_rows = [
            {"title": title, "source": "knowledge/developer/" + title.replace(" ", "-") + ".md",
             "source_id": "language-" + str(index), "chunk_id": "chunk-" + str(index),
             "excerpt": "Reference-only language foundation excerpt", "score": 8.0}
            for index, title in enumerate(titles)
        ]

        def search(query, *args, **kwargs):
            if query in {item[1] for item in draw.LANGUAGE_FOUNDATION_QUERIES}:
                return language_rows
            return [{
                "title": "Task-specific reference", "source": "knowledge/developer/software.md",
                "source_id": "task-source", "chunk_id": "task-chunk",
                "excerpt": "A bounded task reference", "score": 7.0,
            }]

        fake_database = types.SimpleNamespace(database_url=lambda: "postgres://test", ping=lambda: True, database_writes_enabled=lambda: False, matrix_read_only_enabled=lambda: True)
        fake_matrix = types.SimpleNamespace(search=search)
        with patch.dict(sys.modules, {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
        }):
            for ai_id in SERVICE_TESTER_PROFILES:
                with self.subTest(ai_id=ai_id):
                    result = draw.get_agent_knowledge(ai_id, "write a clear technical report")
                    self.assertTrue(result["language_foundation_available"])
                    self.assertEqual(len(result["language_foundation"]), 6)
                    self.assertEqual(result["language_foundation"][0]["title"], titles[0])
                    self.assertEqual(result["authority"], "reference_only")

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
        "GREENCO_CLONE_MATRIX_ENABLED": "false",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.ping", side_effect=AssertionError("database must not be touched while the Matrix gate is closed"))
    def test_closed_matrix_gate_blocks_database_access_and_local_fallback(self, ping):
        result = draw.get_agent_knowledge(
            "greenco-concierge-evolution-test", "project intake and source provenance"
        )
        self.assertEqual(result["retrieval_mode"], "matrix_access_not_verified")
        self.assertFalse(result["retrieval_diagnostics"]["postgres_attempted"])
        self.assertEqual(result["result_count"], 0)
        ping.assert_not_called()

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.matrix_read_only_enabled", return_value=False)
    @patch("database.ping", side_effect=AssertionError("DB ping must not run before identity verification"))
    def test_missing_database_identity_blocks_retrieval_before_ping(self, ping, reader_gate):
        result = draw.get_agent_knowledge(
            "greenco-concierge-evolution-test", "English writing and grammar"
        )
        self.assertEqual(result["retrieval_mode"], "matrix_access_not_verified")
        self.assertEqual(result["retrieval_diagnostics"]["matrix_gate"], "dedicated_least_privilege_reader_not_configured")
        ping.assert_not_called()

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": "srv-not-the-clone",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.ping", side_effect=AssertionError("non-Clone services must not touch Matrix"))
    def test_non_clone_service_cannot_retrieve_clone_knowledge(self, ping):
        result = draw.get_agent_knowledge(
            "greenco-concierge-evolution-test", "project intake and source provenance"
        )
        self.assertEqual(result["retrieval_mode"], "isolated_clone_only")
        self.assertFalse(result["retrieval_diagnostics"]["postgres_attempted"])
        ping.assert_not_called()


if __name__ == "__main__":
    unittest.main()
