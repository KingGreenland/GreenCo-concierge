import hashlib
import unittest
from unittest.mock import patch

import librarian_orchestrator as librarian


class LibrarianResourceAccessTests(unittest.TestCase):
    @patch.object(librarian, "_record_knowledge_access")
    @patch.object(librarian.matrix, "search")
    def test_source_scoped_retrieval_uses_shared_matrix_and_records_access(self, search, audit):
        search.return_value = [{"title": "Webster", "source": "https://example.org/dictionary"}]
        result = librarian.retrieve_approved_source(
            "gravity", source_url="https://example.org/dictionary",
            requester="language-ai", limit=3,
        )
        self.assertEqual(result["result_count"], 1)
        search.assert_called_once_with(
            "gravity", limit=3, jurisdiction_code=None,
            source_url="https://example.org/dictionary",
        )
        audit.assert_called_once()
        self.assertEqual(audit.call_args.kwargs["actor"], "language-ai")

    def test_source_scoped_retrieval_rejects_invalid_url(self):
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.retrieve_approved_source(
                "gravity", source_url="file:///etc/passwd", requester="language-ai"
            )

    @patch.object(librarian, "_record_knowledge_access")
    @patch.object(librarian.matrix.database, "connection")
    @patch.object(librarian.matrix, "ensure_schema")
    def test_model_artifact_retrieval_is_provenance_and_license_gated(self, ensure, connection, audit):
        class Cursor:
            def fetchone(self):
                return {
                    "artifact": b"model-bytes", "sha256": hashlib.sha256(b"model-bytes").hexdigest(),
                    "model_format": "fasttext-ftz", "language_count": 176,
                    "source_id": "source-1", "canonical_url": "https://example.org/model",
                }
        class Conn:
            def execute(self, sql, params):
                self.sql, self.params = sql, params
                return Cursor()
        conn = Conn()
        class Context:
            def __enter__(self): return conn
            def __exit__(self, *args): return False
        connection.return_value = Context()
        result = librarian.retrieve_approved_model_artifact(
            source_url="https://example.org/model", requester="language-ai"
        )
        self.assertEqual(result["artifact"], b"model-bytes")
        normalized_sql = " ".join(conn.sql.split())
        self.assertIn("review_status = 'approved'", normalized_sql)
        self.assertIn("approved_storage", conn.sql)
        audit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
