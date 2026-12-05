import unittest
import uuid
from contextlib import contextmanager
from unittest.mock import patch
import greenco_knowledge_matrix as matrix

class KnowledgeMatrixUnitTests(unittest.TestCase):
    def test_chunking_produces_overlapping_chunks(self):
        content=("alpha beta gamma delta epsilon\n"*90).strip()
        chunks=matrix._chunk_text(content,chunk_chars=300,overlap=40)
        self.assertGreater(len(chunks),1)
        self.assertIn("alpha",chunks[0])
        self.assertIn("epsilon",chunks[-1])
    def test_empty_content(self):
        self.assertEqual(matrix._chunk_text(" \n "),[])
    def test_document_size_is_bounded(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix._chunk_text("x"*(matrix.MAX_DOCUMENT_CHARS+1))
    def test_url_validation(self):
        self.assertEqual(matrix._url("https://example.gov/rules"),"https://example.gov/rules")
        for bad in ("file:///etc/passwd","https://user:pass@example.gov/x"):
            with self.assertRaises(matrix.KnowledgeMatrixError): matrix._url(bad)
    def test_tokens_remove_common_words(self):
        self.assertEqual(matrix._tokens("How to configure DNS records"),["configure","dns","records"])
    def test_new_document_version_supersedes_old_active_version(self):
        source_id = str(uuid.uuid4())
        document_id = str(uuid.uuid4())
        statements = []

        class Cursor:
            def __init__(self, row=None):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "SELECT source_id,title,license_status,review_status" in sql:
                    return Cursor({
                        "source_id": source_id, "title": "Guide",
                        "license_status": "internal", "review_status": "approved",
                    })
                if "INSERT INTO knowledge_documents" in sql:
                    return Cursor({"document_id": document_id})
                return Cursor()

        @contextmanager
        def fake_connection():
            yield Connection()

        with patch.object(matrix, "ensure_schema"), patch.object(matrix.database, "connection", fake_connection):
            matrix.ingest_document(source_id, "first version", title="Guide")
            matrix.ingest_document(source_id, "second version", title="Guide")

        supersede = [item for item in statements if "UPDATE knowledge_documents SET document_status='superseded'" in item[0]]
        self.assertEqual(len(supersede), 2)
        self.assertNotEqual(supersede[0][1][1], supersede[1][1][1])
        inserts = [item for item in statements if "INSERT INTO knowledge_documents" in item[0]]
        self.assertEqual(len(inserts), 2)
        self.assertIn("document_status='active'", inserts[0][0])

    def test_worker_rejects_unknown_operation(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.build_worker_adapter()({"work_order_id":"x","payload":{"operation":"execute_shell"}})
    def test_research_capture_requires_owner_approval_reference(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.store_approved_research(
                canonical_url="https://example.org/research", title="Research",
                content="Evidence text", publisher="Example", authority_level="secondary",
                license_status="approved_storage", topic_keys=["research_science"],
                approval_ref=None,
            )

    def test_research_capture_rejects_non_storable_license(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.store_approved_research(
                canonical_url="https://example.org/research", title="Research",
                content="Evidence text", publisher="Example", authority_level="secondary",
                license_status="link_only", topic_keys=["research_science"],
                approval_ref="approved-work-order-1",
            )

    def test_research_capture_rejects_unknown_topic(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.store_approved_research(
                canonical_url="https://example.org/research", title="Research",
                content="Evidence text", publisher="Example", authority_level="secondary",
                license_status="approved_storage", topic_keys=["made_up_topic"],
                approval_ref="approved-work-order-1",
            )

    def test_worker_search_returns_verified_structured_result(self):
        adapter=matrix.build_worker_adapter()
        with patch.object(matrix,"search",return_value=[{"title":"DNS"}]):
            result=adapter({"work_order_id":"abc","payload":{"operation":"search","query":"DNS"}})
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"],"knowledge_retrieval")
        self.assertEqual(len(result["results"]),1)

if __name__=="__main__": unittest.main()
