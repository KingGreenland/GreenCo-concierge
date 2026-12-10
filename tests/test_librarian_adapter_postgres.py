import unittest
import uuid

import librarian_orchestrator
import greenco_knowledge_matrix as matrix


@unittest.skipUnless(matrix.database.database_url(), "requires disposable PostgreSQL")
class LibrarianAdapterPostgresTests(unittest.TestCase):
    def test_knowledge_adapter_runs_approved_local_library_index(self):
        adapter = librarian_orchestrator.build_worker_adapter()
        result = adapter({
            "work_order_id": str(uuid.uuid4()),
            "domain": "knowledge",
            "payload": {"operation": "index_local_library"},
        })
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("verified"), result)
        self.assertEqual(result.get("completion_kind"), "librarian_library_index")
        self.assertEqual(result["result"].get("errors"), [])


if __name__ == "__main__":
    unittest.main()
