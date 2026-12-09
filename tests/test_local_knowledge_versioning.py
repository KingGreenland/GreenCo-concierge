import hashlib
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import greenco_knowledge_matrix


class FakeConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, params):
        self.calls.append((query, params))


class LocalLibraryVersionTests(unittest.TestCase):
    def test_ingestion_uses_content_hash_version_and_supersedes_old_source(self):
        fake = FakeConnection()

        @contextmanager
        def connection():
            yield fake

        body = "# Test volume\nA deterministic knowledge artifact."
        with patch.object(greenco_knowledge_matrix, "ROOT", Path("/repo")), \
             patch("database.connection", side_effect=connection), \
             patch.object(greenco_knowledge_matrix, "register_source",
                          return_value={"source_id": "source-1"}) as register, \
             patch.object(greenco_knowledge_matrix, "ingest_document",
                          return_value={"document_id": "doc-1", "chunks_added": 1}) as ingest, \
             patch.dict("os.environ", {"GREENCO_KNOWLEDGE_SOURCE_REF": "test-commit"}):
            result = greenco_knowledge_matrix._index_local_library_document(
                Path("/repo/knowledge/programming.md"), body
            )

        digest = hashlib.sha256(body.encode()).hexdigest()
        self.assertEqual(result["content_sha256"], digest)
        self.assertEqual(result["source_version"], "sha256-" + digest[:16])
        query, params = fake.calls[0]
        self.assertIn("review_status='superseded'", query)
        self.assertEqual(params, ("greenco://clone/library/knowledge/programming.md",
                                  "sha256-" + digest[:16]))
        self.assertEqual(register.call_args.kwargs["version_label"], "sha256-" + digest[:16])
        self.assertEqual(register.call_args.kwargs["metadata"]["repository_ref"], "test-commit")
        ingest.assert_called_once()
        self.assertEqual(ingest.call_args.args[0], "source-1")


    def test_source_registration_refreshes_provenance_and_review_state_on_conflict(self):
        class Result:
            def fetchone(self):
                return {"source_id": "source-2", "review_status": "approved",
                        "license_status": "internal"}

        class Connection:
            def __init__(self):
                self.calls = []

            def execute(self, query, params):
                self.calls.append((query, params))
                return Result()

        fake = Connection()

        @contextmanager
        def connection():
            yield fake

        with patch.object(greenco_knowledge_matrix, "ensure_schema"), \
             patch("database.connection", side_effect=connection):
            result = greenco_knowledge_matrix.register_source(
                canonical_url="greenco://clone/library/knowledge/programming.md",
                title="Programming",
                publisher="GreenCo Global",
                source_type="clone_internal_library",
                license_status="internal",
                review_status="approved",
                version_label="sha256-test",
                metadata={"sha256": "test-hash", "repository_ref": "test-commit"},
            )

        self.assertEqual(result["source_id"], "source-2")
        query, params = fake.calls[0]
        self.assertIn("review_status=EXCLUDED.review_status", query)
        self.assertIn("metadata=EXCLUDED.metadata", query)
        self.assertIn("license_status=EXCLUDED.license_status", query)
        self.assertEqual(params[7], "sha256-test")
        self.assertEqual(params[9], "approved")
        self.assertIn("test-commit", params[10])


    def test_failed_replacement_ingestion_does_not_supersede_previous_approved_version(self):
        body = "A replacement document."
        with patch.object(greenco_knowledge_matrix, "ROOT", Path("/repo")), \
             patch("database.connection") as connection, \
             patch.object(greenco_knowledge_matrix, "register_source",
                          return_value={"source_id": "source-3"}), \
             patch.object(greenco_knowledge_matrix, "ingest_document",
                          side_effect=RuntimeError("ingestion failed")):
            with self.assertRaisesRegex(RuntimeError, "ingestion failed"):
                greenco_knowledge_matrix._index_local_library_document(
                    Path("/repo/knowledge/programming.md"), body
                )
        connection.assert_not_called()


    def test_volume_manifest_requires_every_registered_document(self):
        with __import__("tempfile").TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").write_text(
                "| K-001 | `english.md` | English | All agents |\n"
                "| K-013 | `programming.md` | Programming | Creator |\n",
                encoding="utf-8",
            )
            (root / "developer").mkdir()
            (root / "developer" / "english.md").write_text("English foundation", encoding="utf-8")
            (root / "developer" / "programming.md").write_text("Programming foundation", encoding="utf-8")
            paths = greenco_knowledge_matrix._expected_library_volume_paths(root)
            self.assertEqual([x.name for x in paths], ["english.md", "programming.md"])
            (root / "developer" / "programming.md").unlink()
            with self.assertRaisesRegex(Exception, "Registered knowledge volumes are missing"):
                greenco_knowledge_matrix._expected_library_volume_paths(root)


if __name__ == "__main__":
    unittest.main()
