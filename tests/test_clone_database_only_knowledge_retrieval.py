import unittest
from unittest.mock import patch

import greenco_ai_knowledge_draw_points as draws


class CloneDatabaseOnlyRetrievalTests(unittest.TestCase):
    @patch("database.database_url", return_value="postgresql://clone-db")
    @patch("database.ping", return_value=True)
    @patch("greenco_knowledge_matrix.search", return_value=[{
        "title": "Clone library document",
        "source": "greenco://clone/library/knowledge/test.md",
        "source_id": "source-1",
        "excerpt": "Verified database passage",
    }])
    def test_agent_reads_from_clone_database(self, search, ping, database_url):
        result = draws.get_agent_knowledge(
            "greenco-librarian", "database retrieval test", limit=3
        )
        self.assertEqual(result["retrieval_mode"], "clone_postgres_full_text")
        self.assertEqual(result["results"][0]["excerpt"], "Verified database passage")
        self.assertEqual(result["retrieval_diagnostics"]["filesystem_fallback"],
                         "disabled_database_is_source_of_truth")
        search.assert_called()

    @patch("database.database_url", return_value="")
    @patch("database.ping", return_value=False)
    def test_database_unavailable_fails_closed_without_filesystem_fallback(self, ping, database_url):
        with patch.dict("sys.modules", {"greenco_knowledge_retrieval": None}):
            with self.assertRaisesRegex(RuntimeError, "no external or filesystem fallback"):
                draws.get_agent_knowledge("greenco-librarian", "database retrieval test", limit=3)

    def test_unregistered_master_identity_has_no_knowledge_draw(self):
        with self.assertRaises(draws.UnknownAgentDrawPoint):
            draws.get_agent_knowledge("greenco-master-control", "database retrieval test", limit=3)


if __name__ == "__main__":
    unittest.main()
