import unittest
import os
import uuid
from contextlib import contextmanager
from unittest.mock import patch
import greenco_knowledge_matrix as matrix

class KnowledgeMatrixUnitTests(unittest.TestCase):
    def setUp(self):
        self.clone_env = patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        })
        self.clone_env.start()

    def tearDown(self):
        self.clone_env.stop()

    def test_matrix_owner_is_portable_and_master_identity_overrides_flags(self):
        self.assertTrue(matrix.is_matrix_owner_runtime())
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": matrix.greenco_runtime_identity.RENDER_MASTER_SERVICE_ID,
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        }):
            self.assertFalse(matrix.is_matrix_owner_runtime())
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.require_matrix_writer()

    def test_matrix_writes_fail_closed_without_clone_owner_flag(self):
        with patch.dict(os.environ, {"GREENCO_MATRIX_OWNER": "not-clone"}):
            self.assertFalse(matrix.is_matrix_owner_runtime())
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.require_matrix_writer()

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

    def test_matrix_search_fails_closed_without_clone_owner(self):
        with patch.dict(os.environ, {"GREENCO_MATRIX_OWNER": "not-clone"}):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.search("English language")

    def test_repository_source_url_uses_portable_branch_setting(self):
        with patch.dict(os.environ, {"GREENCO_GIT_BRANCH": "integration/clone-portable-brain-language-2026-12-08"}):
            url = matrix.repository_source_url("knowledge/languages/english-language-volume-1.md")
        self.assertIn("/blob/integration/clone-portable-brain-language-2026-12-08/", url)

    def test_repository_version_label_uses_portable_commit_setting(self):
        with patch.dict(os.environ, {"GREENCO_GIT_COMMIT": "abc123def456"}):
            self.assertEqual(matrix.repository_version_label(), "abc123def456")

    def test_matrix_database_access_is_blocked_before_connection_without_isolation(self):
        with patch.dict(os.environ, {"GREENCO_CLONE_MATRIX_ISOLATED": "false"}):
            with patch.object(matrix.database, "database_url", return_value="postgres://not-used"), \
                 patch.object(matrix.database, "connection") as connection, \
                 patch.object(matrix, "_SCHEMA_READY", None):
                with self.assertRaises(matrix.KnowledgeMatrixError):
                    matrix.ensure_schema()
                connection.assert_not_called()

    def test_matrix_ownership_read_is_blocked_before_isolation_without_connection(self):
        with patch.dict(os.environ, {"GREENCO_CLONE_MATRIX_ISOLATED": "false"}):
            with patch.object(matrix.database, "database_url", return_value="postgres://not-used"), \
                 patch.object(matrix.database, "connection") as connection:
                with self.assertRaises(matrix.KnowledgeMatrixError):
                    matrix.matrix_ownership_status()
                connection.assert_not_called()

    def test_matrix_owner_flag_is_not_enough_without_isolation_gate(self):
        with patch.dict(os.environ, {"GREENCO_CLONE_MATRIX_ISOLATED": "false", "GREENCO_MATRIX_OWNER": "clone"}):
            self.assertFalse(matrix.is_clone_matrix_runtime())
            self.assertFalse(matrix.is_matrix_owner_runtime())

if __name__=="__main__": unittest.main()
