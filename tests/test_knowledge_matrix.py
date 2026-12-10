import unittest
import uuid
from contextlib import contextmanager
from unittest.mock import patch
import greenco_knowledge_matrix as matrix

class KnowledgeMatrixUnitTests(unittest.TestCase):
    def setUp(self):
        self.owner_env = patch.dict("os.environ", {
            "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
        })
        self.owner_env.start()
        self.addCleanup(self.owner_env.stop)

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
            patch.object(matrix, "require_matrix_writer"),
            patch.object(matrix.database, "matrix_writer_connection", side_effect=connection),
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
            patch.object(matrix, "require_matrix_writer"),
            patch.object(matrix.database, "matrix_writer_connection", side_effect=connection),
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

        with patch.object(matrix, "ensure_schema"), patch.object(matrix, "require_matrix_writer"), patch.object(matrix.database, "matrix_writer_connection", fake_connection):
            matrix.ingest_document(source_id, "first version", title="Guide")
            matrix.ingest_document(source_id, "second version", title="Guide")

        supersede = [item for item in statements if "UPDATE knowledge_documents SET document_status='superseded'" in item[0]]
        self.assertEqual(len(supersede), 2)
        self.assertNotEqual(supersede[0][1][1], supersede[1][1][1])
        inserts = [item for item in statements if "INSERT INTO knowledge_documents" in item[0]]
        self.assertEqual(len(inserts), 2)
        self.assertIn("document_status='active'", inserts[0][0])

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


    def test_matrix_writer_is_exclusive_to_clone_service_and_owner_flag(self):
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
            "GREENCO_MATRIX_OWNER": "read_only",
        }, clear=False):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "Clone Concierge"):
                matrix.require_matrix_writer()
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_MATRIX_WRITER_ENABLED": "false",
        }, clear=False):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "writer is disabled"):
                matrix.require_matrix_writer()

    def test_non_owner_schema_check_is_read_only(self):
        class Cursor:
            def fetchone(self):
                return {
                    "topics": "knowledge_topics", "jurisdictions": "knowledge_jurisdictions",
                    "sources": "knowledge_sources", "documents": "knowledge_documents",
                    "chunks": "knowledge_chunks", "source_topics": "knowledge_source_topics",
                    "research_tasks": "knowledge_research_tasks", "access_audit": "knowledge_access_audit",
                    "ingestion_runs": "knowledge_ingestion_runs", "test_cases": "knowledge_test_cases",
                    "ownership": "knowledge_matrix_ownership",
                }
        class Connection:
            def execute(self, sql, args=None):
                self.sql = sql
                return Cursor()
        @contextmanager
        def connection():
            yield Connection()
        with (
            patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
                                      "GREENCO_MATRIX_OWNER": "read_only"}),
            patch.object(matrix.database, "matrix_reader_database_url", return_value="postgres://redacted"),
            patch.object(matrix.database, "matrix_reader_connection", side_effect=connection),
            patch.object(matrix.database, "initialize_once") as initialize,
            patch.object(matrix, "_SCHEMA_READY", None),
        ):
            matrix.ensure_schema()
            initialize.assert_not_called()

    def test_runtime_schema_bootstrap_and_ownership_transfer_are_disabled(self):
        statements = []
        class Cursor:
            def fetchone(self):
                return {
                    "topics": None, "jurisdictions": None, "sources": None, "documents": None,
                    "chunks": None, "source_topics": None, "research_tasks": None,
                    "access_audit": None, "ingestion_runs": None, "test_cases": None, "ownership": None,
                }
        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                return Cursor()
        @contextmanager
        def connection():
            yield Connection()
        with (
            patch.object(matrix.database, "matrix_reader_database_url", return_value="postgres://redacted"),
            patch.object(matrix.database, "matrix_reader_connection", side_effect=connection),
            patch.object(matrix.database, "matrix_writer_connection") as writer,
            patch.object(matrix.database, "initialize_once") as initialize,
            patch.object(matrix, "_SCHEMA_READY", None),
        ):
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "runtime DDL is disabled"):
                matrix.ensure_schema()
        writer.assert_not_called()
        initialize.assert_not_called()
        self.assertFalse(any("CREATE TABLE" in sql or "INSERT INTO" in sql for sql, _ in statements))

    def test_matrix_source_write_is_rejected_on_master_identity(self):
        with patch.dict("os.environ", {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
                                      "GREENCO_MATRIX_OWNER": "read_only"}):
            with patch.object(matrix, "ensure_schema"):
                with self.assertRaises(matrix.KnowledgeMatrixError):
                    matrix.register_source(canonical_url="https://example.gov/x", title="Test")

if __name__=="__main__": unittest.main()
