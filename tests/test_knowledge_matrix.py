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
        for bad in (
            "file:///etc/passwd", "http://example.gov/x",
            "https://user:pass@example.gov/x", "https://example.gov:8443/x",
            "https://example.gov/x?api_key=secret", "https://[::1",
        ):
            with self.assertRaises(matrix.KnowledgeMatrixError): matrix._url(bad)
    def test_local_index_reader_preserves_hash_and_rejects_symlinks(self):
        import hashlib
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "knowledge"
            root.mkdir()
            path = root / "guide.md"
            content = "A local knowledge source."
            path.write_text(content, encoding="utf-8")
            loaded, digest = matrix._read_local_knowledge_file(path, root)
            self.assertEqual(loaded, content)
            self.assertEqual(digest, hashlib.sha256(content.encode()).hexdigest())

            link = root / "linked.md"
            try:
                link.symlink_to(path)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks are unavailable in this test environment.")
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix._read_local_knowledge_file(link, root)

    def test_local_index_reader_rejects_files_outside_knowledge_root(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "knowledge"
            root.mkdir()
            outside = Path(tmp) / "outside.md"
            outside.write_text("not inside the knowledge tree", encoding="utf-8")
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix._read_local_knowledge_file(outside, root)

    def test_tokens_remove_common_words(self):
        self.assertEqual(matrix._tokens("How to configure DNS records"),["configure","dns","records"])
    def test_create_or_get_research_task_reuses_active_task_after_advisory_lock(self):
        existing = {
            "task_id": "task-existing", "query_text": "DNS: configure resolver",
            "jurisdiction_code": "US", "requested_by": "owner", "status": "queued",
            "priority": 60, "created_at": None, "updated_at": None,
        }
        statements = []

        class Cursor:
            def __init__(self, row=None):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "SELECT task_id::text" in sql:
                    return Cursor(existing)
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with (
            patch.object(matrix, "ensure_schema"),
            patch.object(matrix.database, "connection", side_effect=connection),
        ):
            result = matrix.create_or_get_research_task(
                "DNS: configure resolver", jurisdiction_code="US", requested_by="owner"
            )
        self.assertFalse(result["created"])
        self.assertEqual(result["task"]["task_id"], "task-existing")
        self.assertIn("pg_advisory_xact_lock", statements[0][0])
        self.assertFalse(any("INSERT INTO knowledge_research_tasks" in sql for sql, _ in statements))

    def test_create_or_get_research_task_inserts_and_audits_when_missing(self):
        created = {
            "task_id": "task-new", "query_text": "DNS: configure resolver",
            "jurisdiction_code": "US", "requested_by": "owner", "status": "queued",
            "priority": 60, "created_at": None, "updated_at": None,
        }
        statements = []

        class Cursor:
            def __init__(self, row=None):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "SELECT task_id::text" in sql:
                    return Cursor(None)
                if "INSERT INTO knowledge_research_tasks" in sql:
                    return Cursor(created)
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with (
            patch.object(matrix, "ensure_schema"),
            patch.object(matrix.database, "connection", side_effect=connection),
        ):
            result = matrix.create_or_get_research_task(
                "DNS: configure resolver", jurisdiction_code="US", requested_by="owner"
            )
        self.assertTrue(result["created"])
        self.assertEqual(result["task"]["task_id"], "task-new")
        self.assertTrue(any("INSERT INTO knowledge_research_tasks" in sql for sql, _ in statements))
        self.assertTrue(any("research_task_create" in sql for sql, _ in statements))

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
                if "FROM knowledge_sources WHERE source_id=%s::uuid" in sql:
                    return Cursor({
                        "source_id": source_id, "title": "Guide", "canonical_url": None,
                        "source_type": "internal_repository", "license_status": "internal",
                        "review_status": "approved", "metadata": {},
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

    def test_external_ingestion_requires_matching_admission_proof(self):
        source_id = str(uuid.uuid4())
        statements = []

        class Cursor:
            def __init__(self, row=None):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def __init__(self, metadata):
                self.metadata = metadata

            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "SELECT source_id,title,canonical_url,source_type" in sql:
                    return Cursor({
                        "source_id": source_id, "title": "External guide",
                        "canonical_url": "https://example.org/guide",
                        "source_type": "official_guidance",
                        "license_status": "approved_storage", "review_status": "approved",
                        "metadata": self.metadata,
                    })
                return Cursor({"document_id": str(uuid.uuid4())})

        @contextmanager
        def connection(metadata):
            yield Connection(metadata)

        content = "A verified external reference with enough content for an ingestion check. " * 8
        digest = __import__("hashlib").sha256(content.encode()).hexdigest()
        invalid_metadata = {"admission": {
            "decision": "GOOD_TO_FILE", "sha256": "0" * 64,
            "canonical_url": "https://example.org/guide",
            "license_status": "approved_storage", "scanner_version": "scanner/1",
            "approved_by": "owner", "approval_ref": "review:1",
        }}
        with (
            patch.object(matrix, "ensure_schema"),
            patch.object(matrix.database, "connection", side_effect=lambda: connection(invalid_metadata)),
        ):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "admission evidence"):
                matrix.ingest_document(source_id, content)

        valid_metadata = {"admission": {
            "decision": "GOOD_TO_FILE", "sha256": digest,
            "canonical_url": "https://example.org/guide",
            "license_status": "approved_storage", "scanner_version": "scanner/1",
            "approved_by": "owner", "approval_ref": "review:1",
        }}
        statements.clear()
        with (
            patch.object(matrix, "ensure_schema"),
            patch.object(matrix.database, "connection", side_effect=lambda: connection(valid_metadata)),
        ):
            result = matrix.ingest_document(source_id, content)
        self.assertTrue(result["document_id"])
        self.assertTrue(any("INSERT INTO knowledge_documents" in sql for sql, _ in statements))

    def test_source_approval_persists_matching_admission_evidence_and_audit(self):
        source_id = str(uuid.uuid4())
        digest = "a" * 64
        statements = []

        class Cursor:
            def __init__(self, row=None):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "SELECT source_id::text AS source_id,canonical_url,source_type,review_status,metadata" in sql:
                    return Cursor({
                        "source_id": source_id, "canonical_url": "https://example.org/guide",
                        "source_type": "official_guidance", "review_status": "pending", "metadata": {},
                    })
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        admission = {
            "decision": "GOOD_TO_FILE", "sha256": digest,
            "scanner_version": "scanner/1", "canonical_url": "https://example.org/guide",
            "license_status": "approved_storage", "approved_by": "owner@example.org",
            "approval_ref": "review:123",
        }
        with patch.object(matrix, "ensure_schema"), patch.object(matrix.database, "connection", connection):
            result = matrix.approve_source(
                source_id, admission, reviewer="owner@example.org", note="Reviewed source terms and scan."
            )
        self.assertEqual(result["review_status"], "approved")
        self.assertEqual(result["content_sha256"], digest)
        self.assertTrue(any("UPDATE knowledge_sources SET review_status='approved'" in sql for sql, _ in statements))
        self.assertTrue(any("INSERT INTO knowledge_reviews" in sql for sql, _ in statements))
        self.assertTrue(any("source_approve" in sql for sql, _ in statements))

    def test_source_approval_rejects_mismatched_or_unattributed_proof(self):
        source_id = str(uuid.uuid4())
        admission = {
            "decision": "GOOD_TO_FILE", "sha256": "a" * 64,
            "scanner_version": "scanner/1", "canonical_url": "https://wrong.example/guide",
            "license_status": "approved_storage", "approved_by": "someone-else",
            "approval_ref": "review:123",
        }
        with patch.object(matrix, "ensure_schema"):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.approve_source(source_id, admission, reviewer="owner", note="Review")

    def test_source_rejection_is_audited(self):
        source_id = str(uuid.uuid4())
        statements = []

        class Cursor:
            def fetchone(self):
                return {"source_id": source_id, "review_status": "pending"}

        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with patch.object(matrix, "ensure_schema"), patch.object(matrix.database, "connection", connection):
            result = matrix.reject_source(source_id, reviewer="owner", note="Rights could not be confirmed.")
        self.assertEqual(result["review_status"], "rejected")
        self.assertTrue(any("source_reject" in sql for sql in statements))

    def test_retrieval_query_excludes_unapproved_storage_licenses(self):
        statements = []

        class Cursor:
            def fetchall(self):
                return []

        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                return Cursor()

        @contextmanager
        def connection():
            yield Connection()

        with patch.object(matrix, "ensure_schema"), patch.object(matrix.database, "connection", connection):
            self.assertEqual(matrix.search("network security"), [])
        query = next(sql for sql in statements if "knowledge_chunks" in sql)
        self.assertIn("s.license_status IN ('approved_storage','public_domain','internal')", query)

    def test_research_task_list_rejects_invalid_filters(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.list_research_tasks(status="running")
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.list_research_tasks(limit=0)
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.list_research_tasks(limit=101)
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.list_research_tasks(limit=True)

    def test_worker_rejects_unknown_operation(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.build_worker_adapter()({"work_order_id":"x","payload":{"operation":"execute_shell"}})
    def test_worker_search_returns_verified_structured_result(self):
        adapter=matrix.build_worker_adapter()
        with patch.object(matrix,"search",return_value=[{"title":"DNS"}]):
            result=adapter({"work_order_id":"abc","payload":{"operation":"search","query":"DNS"}})
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"],"knowledge_retrieval")
        self.assertEqual(len(result["results"]),1)

if __name__=="__main__": unittest.main()
