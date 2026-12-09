import unittest
from unittest.mock import patch

import greenco_ai_knowledge_draw_points as draws

CLONE_ENV = {
    "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
    "GREENCO_CLONE_MATRIX_ENABLED": "true",
    "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    "GREENCO_CLONE_DB_ISOLATED": "true",
    "GREENCO_CLONE_DATABASE_NAME": "greenco_clone_matrix",
    "GREENCO_CLONE_DATABASE_HOST": "clone-db.synthetic.invalid",
    "DATABASE_URL": "postgresql://user:pass@clone-db.synthetic.invalid/greenco_clone_matrix",
}


class CloneDatabaseOnlyRetrievalTests(unittest.TestCase):
    @patch.dict("os.environ", CLONE_ENV, clear=True)
    @patch("database.database_writes_enabled", return_value=True)
    @patch("database.database_url", return_value="postgresql://user:pass@clone-db.synthetic.invalid/greenco_clone_matrix")
    @patch("database.ping", return_value=True)
    @patch("greenco_knowledge_matrix.search", return_value=[{
        "title": "Clone library document",
        "source": "greenco://clone/library/knowledge/test.md",
        "source_id": "source-1",
        "excerpt": "Verified database passage",
    }])
    def test_agent_reads_from_clone_database(self, search, ping, database_url, db_gate):
        result = draws.get_agent_knowledge(
            "greenco-filing-system-clone", "database retrieval test", limit=3
        )
        self.assertEqual(result["retrieval_mode"], "clone_postgres_full_text")
        self.assertEqual(result["results"][0]["excerpt"], "Verified database passage")
        self.assertEqual(result["retrieval_diagnostics"]["filesystem_fallback"],
                         "disabled_database_is_source_of_truth")
        search.assert_called()

    @patch.dict("os.environ", CLONE_ENV, clear=True)
    @patch("database.database_writes_enabled", return_value=True)
    @patch("database.database_url", return_value="postgresql://user:pass@clone-db.synthetic.invalid/greenco_clone_matrix")
    @patch("database.ping", return_value=False)
    def test_database_unavailable_returns_explicit_unavailable_without_fallback(
        self, ping, database_url, db_gate
    ):
        result = draws.get_agent_knowledge(
            "greenco-filing-system-clone", "database retrieval test", limit=3
        )
        self.assertEqual(result["retrieval_mode"], "unavailable")
        self.assertEqual(result["result_count"], 0)
        self.assertEqual(result["retrieval_diagnostics"]["filesystem_fallback"],
                         "disabled_database_is_source_of_truth")
        self.assertEqual(result["retrieval_diagnostics"]["postgres_error_code"], "RuntimeError")

    def test_unregistered_master_identity_has_no_knowledge_draw(self):
        with self.assertRaises(draws.UnknownAgentDrawPoint):
            draws.get_agent_knowledge("greenco-master-control", "database retrieval test", limit=3)


if __name__ == "__main__":
    unittest.main()
