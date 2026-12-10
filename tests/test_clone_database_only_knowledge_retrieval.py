import unittest
from unittest.mock import patch

import greenco_ai_knowledge_draw_points as draws

CLONE_ENV = {
    "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
    "GREENCO_CLONE_MATRIX_ENABLED": "true",
    "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    "GREENCO_CLONE_DB_ISOLATED": "false",
    "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
    "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL": "postgresql://reader:pass@clone-db.synthetic.invalid/greenco_clone_matrix",
    "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
    "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
    "DATABASE_URL": "postgresql://user:pass@clone-db.synthetic.invalid/greenco_clone_matrix",
}


class CloneDatabaseOnlyRetrievalTests(unittest.TestCase):
    @patch.dict("os.environ", CLONE_ENV, clear=True)
    @patch("database.matrix_read_only_enabled", return_value=True)
    @patch("greenco_knowledge_matrix.search", return_value=[{
        "title": "Clone library document",
        "source": "greenco://clone/library/knowledge/test.md",
        "source_id": "source-1",
        "excerpt": "Verified database passage",
    }])
    def test_agent_reads_from_clone_database(self, search, matrix_reader):
        result = draws.get_agent_knowledge(
            "greenco-filing-system-clone", "database retrieval test", limit=3
        )
        self.assertEqual(result["retrieval_mode"], "clone_postgres_full_text")
        self.assertEqual(result["results"][0]["excerpt"], "Verified database passage")
        self.assertEqual(result["retrieval_diagnostics"]["filesystem_fallback"],
                         "disabled_database_is_source_of_truth")
        search.assert_called()

    @patch.dict("os.environ", CLONE_ENV, clear=True)
    @patch("database.matrix_read_only_enabled", return_value=True)
    @patch("greenco_knowledge_matrix.search", return_value=[{
        "title": "Shared Clone knowledge",
        "source": "greenco://clone/library/knowledge/shared.md",
        "source_id": "shared-source",
        "excerpt": "Authorized read-only library evidence",
    }])
    def test_every_registered_clone_agent_can_retrieve_shared_library_evidence(
        self, search, matrix_reader
    ):
        from greenco_agent_tester import SERVICE_TESTER_PROFILES
        for ai_id in SERVICE_TESTER_PROFILES:
            with self.subTest(ai_id=ai_id):
                result = draws.get_agent_knowledge(ai_id, "shared library access test", limit=3)
                self.assertEqual(result["retrieval_mode"], "clone_postgres_full_text")
                self.assertEqual(result["result_count"], 1)
                self.assertEqual(result["results"][0]["source_id"], "shared-source")
        self.assertTrue(search.called)

    @patch.dict("os.environ", CLONE_ENV, clear=True)
    @patch("database.matrix_read_only_enabled", return_value=True)
    @patch("greenco_knowledge_matrix.search", side_effect=RuntimeError("reader_role_rejected"))
    def test_database_unavailable_returns_explicit_unavailable_without_fallback(
        self, search, matrix_reader
    ):
        result = draws.get_agent_knowledge(
            "greenco-filing-system-clone", "database retrieval test", limit=3
        )
        self.assertEqual(result["retrieval_mode"], "unavailable")
        self.assertEqual(result["result_count"], 0)
        self.assertEqual(result["retrieval_diagnostics"]["filesystem_fallback"],
                         "disabled_database_is_source_of_truth")
        self.assertEqual(result["retrieval_diagnostics"]["postgres_error_code"], "RuntimeError")


    def test_reader_gate_stays_closed_without_separate_reader_url(self):
        with patch.dict("os.environ", CLONE_ENV, clear=True):
            import os
            os.environ.pop("GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL", None)
            self.assertFalse(__import__("database").matrix_read_only_enabled())

    def test_existing_research_worker_can_query_genetics_knowledge(self):
        point = draws.draw_point_for("greenco-knowledge-research-worker")
        self.assertIn("research_science", point["topics"])
        self.assertTrue(any("genetics" in query for query in point["starter_queries"]))
        self.assertIn("physics", point["topics"])
        self.assertIn("astronomy_astrophysics", point["topics"])
        self.assertIn("critical_thinking", point["topics"])
        self.assertTrue(any("falsifiability" in query for query in point["starter_queries"]))

    def test_unregistered_master_identity_has_no_knowledge_draw(self):
        with self.assertRaises(draws.UnknownAgentDrawPoint):
            draws.get_agent_knowledge("greenco-master-control", "database retrieval test", limit=3)


if __name__ == "__main__":
    unittest.main()
