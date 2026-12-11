import unittest
import uuid
import json
import tempfile
from pathlib import Path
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
    def test_internal_clone_library_uri_is_valid(self):
        self.assertEqual(
            matrix._url("greenco://clone/library/knowledge/developer/english.md"),
            "greenco://clone/library/knowledge/developer/english.md",
        )
        for bad in (
            "greenco://master/library/knowledge/english.md",
            "greenco://clone/library/../../secrets.txt",
            "greenco://clone/other/english.md",
        ):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix._url(bad)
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

    def test_volume_manifest_accepts_only_existing_unique_library_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "developer").mkdir()
            (root / "developer" / "english.md").write_text("# English", encoding="utf-8")
            (root / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").write_text(
                "| Volume | File |\n|---|---|\n| K-001 | `english.md` |\n",
                encoding="utf-8",
            )
            paths = matrix._expected_library_volume_paths(root)
            self.assertEqual([p.name for p in paths], ["english.md"])

    def test_repository_volume_manifest_resolves_all_authored_volumes(self):
        paths = matrix._expected_library_volume_paths(matrix.ROOT / "knowledge")
        names = {path.name for path in paths}
        self.assertIn("english-language-foundation.md", names)
        self.assertIn("vocabulary-writing-and-communication-foundations.md", names)
        self.assertGreaterEqual(len(paths), 10)

    def test_public_volume_manifest_validation_is_offline_and_complete(self):
        with patch.object(matrix.database, "connection") as connection:
            report = matrix.validate_local_library_manifest()
        self.assertTrue(report["valid"])
        self.assertEqual(report["expected_volumes"], 25)
        self.assertEqual(len(report["paths"]), 25)
        connection.assert_not_called()

    def test_all_indexed_volumes_are_in_portable_runtime_manifest(self):
        paths = matrix._expected_library_volume_paths(matrix.ROOT / "knowledge")
        manifest = json.loads((matrix.ROOT / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        required = set(manifest["required_files"])
        for path in paths:
            with self.subTest(path=path.name):
                self.assertIn(path.relative_to(matrix.ROOT).as_posix(), required)

    def test_invalid_volume_manifest_fails_before_database_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").write_text(
                "| Volume | File |\n|---|---|\n| K-001 | `../../outside.md` |\n",
                encoding="utf-8",
            )
            with (
                patch.object(matrix, "KNOWLEDGE_DIR", root / "developer"),
                patch.object(matrix, "ensure_schema") as ensure,
                patch.object(matrix.database, "connection") as connection,
            ):
                with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "escapes"):
                    matrix.index_local_library()
                ensure.assert_not_called()
                connection.assert_not_called()

    def test_volume_manifest_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = Path(tmp).parent / "outside-volume.md"
            outside.write_text("# outside", encoding="utf-8")
            try:
                (root / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").write_text(
                    "| Volume | File |\n|---|---|\n| K-001 | `../../outside-volume.md` |\n",
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "escapes"):
                    matrix._expected_library_volume_paths(root)
            finally:
                outside.unlink(missing_ok=True)

    def test_volume_manifest_rejects_duplicate_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "developer").mkdir()
            (root / "developer" / "english.md").write_text("# English", encoding="utf-8")
            (root / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").write_text(
                "| Volume | File |\n|---|---|\n| K-001 | `english.md` |\n| K-002 | `english.md` |\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(matrix.KnowledgeMatrixError, "duplicate"):
                matrix._expected_library_volume_paths(root)

    def test_matrix_connection_check_uses_read_only_session(self):
        class Cursor:
            def fetchone(self):
                return {
                    "knowledge_sources": True,
                    "knowledge_documents": True,
                    "knowledge_chunks": True,
                    "knowledge_jurisdictions": True,
                }
        class Connection:
            def execute(self, sql):
                self.sql = sql
                return Cursor()

        fake = Connection()

        @contextmanager
        def matrix_read_only_connection():
            yield fake

        with (
            patch.object(matrix.database, "matrix_read_only_connection", side_effect=matrix_read_only_connection) as read_only,
            patch.object(matrix.database, "connection") as writable,
        ):
            result = matrix.matrix_connection_check()
        self.assertTrue(result["ready"])
        self.assertTrue(result["read_only"])
        self.assertTrue(fake.sql.strip().upper().startswith("SELECT"))
        read_only.assert_called_once_with()
        writable.assert_not_called()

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


    def test_search_uses_only_the_dedicated_read_only_matrix_connection(self):
        class Cursor:
            def fetchall(self):
                return []
        class Connection:
            def __init__(self):
                self.statements = []
            def execute(self, sql, params=None):
                self.statements.append(sql.strip().upper())
                return Cursor()
        fake = Connection()

        @contextmanager
        def matrix_reader():
            yield fake

        with (
            patch.object(matrix, "verify_schema"),
            patch.object(matrix.database, "matrix_read_only_connection", side_effect=matrix_reader) as reader,
            patch.object(matrix.database, "connection") as writable,
        ):
            self.assertEqual(matrix.search("test query"), [])
        reader.assert_called_once()
        writable.assert_not_called()
        self.assertTrue(all(sql.startswith("SELECT") or sql.startswith("WITH") for sql in fake.statements))
        self.assertTrue(any("LICENSE_STATUS IN ('APPROVED_STORAGE','PUBLIC_DOMAIN','INTERNAL')" in sql for sql in fake.statements))


    def test_search_returns_source_license_and_review_status_for_export_gates(self):
        from datetime import datetime, timezone
        row = {
            "chunk_id": "chunk-1", "chunk_text": "architecture and reference content",
            "title": "Synthetic public guide", "source_id": "source-1",
            "canonical_url": "https://public.example/guide", "publisher": "Synthetic",
            "authority_level": "primary", "jurisdiction_code": None,
            "version_label": "v1", "retrieved_at": datetime.now(timezone.utc),
            "license_status": "public_domain", "review_status": "approved",
        }
        class Cursor:
            def fetchall(self): return [row]
        class Connection:
            def execute(self, sql, params=None):
                self.sql = sql
                return Cursor()
        fake = Connection()
        @contextmanager
        def reader():
            yield fake
        with patch.object(matrix, "verify_schema"), patch.object(
            matrix.database, "matrix_read_only_connection", side_effect=reader
        ):
            results = matrix.search("synthetic public guide")
        self.assertEqual(results[0]["matched_terms"], ["guide", "public", "synthetic"])
        self.assertEqual(results[0]["license_status"], "public_domain")
        self.assertEqual(results[0]["review_status"], "approved")
        self.assertIn("s.license_status", fake.sql)
        self.assertIn("s.review_status", fake.sql)



if __name__=="__main__": unittest.main()
