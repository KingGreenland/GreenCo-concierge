import os
import unittest
import uuid
from unittest.mock import patch

import database
import greenco_ai_knowledge_draw_points as draws
import librarian_orchestrator
import greenco_knowledge_matrix as matrix


@unittest.skipUnless(matrix.database.database_url(), "requires disposable PostgreSQL")
class LibrarianAdapterPostgresTests(unittest.TestCase):
    def test_knowledge_adapter_indexes_library_and_all_agents_retrieve_english(self):
        adapter = librarian_orchestrator.build_worker_adapter()
        result = adapter({
            "work_order_id": str(uuid.uuid4()),
            "domain": "knowledge",
            "payload": {"operation": "index_local_library"},
        })
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("verified"), result)
        self.assertEqual(result.get("completion_kind"), "librarian_library_index")
        indexed = result["result"]
        self.assertEqual(indexed.get("errors"), [])
        self.assertGreaterEqual(indexed.get("expected_volumes", 0), 22)
        self.assertGreaterEqual(indexed.get("documents_added", 0), 22)

        # Build a disposable, least-privilege Matrix reader inside this CI-only
        # PostgreSQL service. The application writer URL is never reused by the
        # retrieval path.
        with database.connection() as conn:
            conn.execute(
                "CREATE ROLE greenco_matrix_reader LOGIN PASSWORD 'greenco_matrix_reader_test' "
                "NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS"
            )
            conn.execute("GRANT CONNECT ON DATABASE greenco_acceptance TO greenco_matrix_reader")
            conn.execute("GRANT USAGE ON SCHEMA public TO greenco_matrix_reader")
            conn.execute(
                "GRANT SELECT ON TABLE knowledge_sources, knowledge_documents, "
                "knowledge_chunks, knowledge_jurisdictions TO greenco_matrix_reader"
            )

        reader_url = (
            "postgresql://greenco_matrix_reader:greenco_matrix_reader_test@"
            "localhost:5432/greenco_acceptance"
        )
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL": reader_url,
        }):
            self.assertTrue(database.matrix_read_only_enabled())
            for ai_id in sorted(draws.AGENT_DRAW_POINTS):
                report = draws.get_agent_knowledge(
                    ai_id, "English roots prefixes suffixes parts of speech", limit=5
                )
                self.assertEqual(report["retrieval_mode"], "clone_postgres_full_text", (ai_id, report))
                self.assertTrue(report["retrieval_diagnostics"]["postgres_succeeded"], (ai_id, report))
                self.assertTrue(report["language_foundation_available"], (ai_id, report))
                self.assertTrue(report["language_foundation"], (ai_id, report))
                self.assertEqual(len(report["language_foundation"]), 5, (ai_id, report))


if __name__ == "__main__":
    unittest.main()
