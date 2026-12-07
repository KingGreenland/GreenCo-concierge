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
            def __init__(self):
                self.current_digest = None
                self.current_chars = 0
                self.current_chunks = 0
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "SELECT source_id,title,license_status,review_status" in sql:
                    return Cursor({
                        "source_id": source_id, "title": "Guide",
                        "license_status": "internal", "review_status": "approved",
                    })
                if "SELECT document_id::text AS document_id FROM knowledge_documents" in sql:
                    return Cursor(None)
                if "SELECT d.content_sha256,d.content_chars,COUNT(k.chunk_id)" in sql:
                    return Cursor({
                        "content_sha256": self.current_digest,
                        "content_chars": self.current_chars,
                        "chunk_count": self.current_chunks,
                    })
                if "INSERT INTO knowledge_documents" in sql:
                    self.current_digest = args[4]
                    self.current_chars = args[5]
                    self.current_chunks = 0
                    return Cursor({"document_id": document_id})
                if "INSERT INTO knowledge_chunks" in sql:
                    self.current_chunks += 1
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

    def test_index_worker_does_not_verify_incomplete_reconciliation(self):
        adapter = matrix.build_worker_adapter()
        with patch.object(matrix, "index_local_library", return_value={
            "complete": False, "errors": [], "documents_seen": 1,
            "documents_verified": 0, "documents_added": 0,
        }):
            result = adapter({"work_order_id": "incomplete-index", "payload": {"operation": "index_local_library"}})
        self.assertFalse(result["verified"])
        self.assertEqual(result["storage_state"], "incomplete")

    def test_worker_search_returns_verified_structured_result(self):
        adapter=matrix.build_worker_adapter()
        with patch.object(matrix,"search",return_value=[{"title":"DNS"}]):
            result=adapter({"work_order_id":"abc","payload":{"operation":"search","query":"DNS"}})
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"],"knowledge_retrieval")
        self.assertEqual(len(result["results"]),1)

    def test_search_can_scope_results_to_a_registered_source(self):
        statements = []

        class Cursor:
            def fetchall(self):
                return []

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                return Cursor()

        @contextmanager
        def fake_connection():
            yield Connection()

        source_url = "https://www.gutenberg.org/cache/epub/29765/pg29765.txt"
        with patch.object(matrix, "ensure_schema"), patch.object(matrix.database, "connection", fake_connection):
            result = matrix.search("Webster definition", source_url=source_url)

        self.assertEqual(result, [])
        self.assertIn("s.canonical_url=%s", statements[0][0])
        self.assertEqual(statements[0][1][2], source_url)
        self.assertEqual(statements[0][1][3], source_url)


if __name__=="__main__": unittest.main()


class WebDesignKnowledgeAcceptanceTests(unittest.TestCase):
    def test_web_design_guide_is_populated_and_lexically_retrievable(self):
        from pathlib import Path
        import greenco_knowledge_retrieval as retrieval

        guide_path = Path(__file__).resolve().parents[1] / "knowledge" / "developer" / "secure-web-design-and-modern-ui.md"
        body = guide_path.read_text(encoding="utf-8")
        required_sections = (
            "## 2. Discovery, requirements and information architecture",
            "## 4. Semantic HTML and progressive enhancement",
            "## 6. Responsive and mobile-first design",
            "## 8. Accessibility engineering",
            "## 9. Performance and connection resilience",
            "## 10. Frontend and web application security",
            "## 12. Testing and acceptance",
        )
        for section in required_sections:
            self.assertIn(section, body)
        results = retrieval.search(
            "responsive semantic HTML WCAG keyboard accessibility performance",
            limit=5,
        )
        self.assertTrue(results)
        self.assertIn(
            "knowledge/developer/secure-web-design-and-modern-ui.md",
            [item["source"] for item in results],
        )

    def test_web_design_source_manifest_is_rights_gated_and_link_only(self):
        import json
        from pathlib import Path

        manifest_path = Path(__file__).resolve().parents[1] / "knowledge" / "external-source-metadata.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        web_sources = [item for item in manifest["sources"] if "web_design" in item["topics"]]
        urls = {item["canonical_url"] for item in web_sources}
        self.assertGreaterEqual(len(web_sources), 8)
        self.assertIn("https://www.w3.org/WAI/ARIA/apg/", urls)
        self.assertIn("https://web.dev/performance/", urls)
        for item in web_sources:
            self.assertEqual(item["license_status"], "link_only")
            self.assertEqual(item["review_status"], "pending")
            self.assertFalse(item["metadata"]["content_stored"])


class SoftwareEngineeringKnowledgeAcceptanceTests(unittest.TestCase):
    def test_software_engineering_guide_is_populated_and_retrievable(self):
        from pathlib import Path
        import greenco_knowledge_retrieval as retrieval

        guide_path = Path(__file__).resolve().parents[1] / "knowledge" / "developer" / "software-engineering-and-programming-comprehensive.md"
        body = guide_path.read_text(encoding="utf-8")
        required_sections = (
            "## 2. Requirements and problem definition",
            "## 5. Architecture and module design",
            "## 7. Data, transactions and migrations",
            "## 8. Python 3.12 engineering practices",
            "## 9. Concurrency, asynchronous work and backpressure",
            "## 10. Testing strategy",
            "## 12. Git, branching and change control",
            "## 14. CI/CD and release engineering",
            "## 15. Secure software development",
            "## 16. AI-assisted coding and agent governance",
        )
        for section in required_sections:
            self.assertIn(section, body)
        results = retrieval.search(
            "Python 3.12 Git version control unit tests secure software development packaging type hints concurrency",
            limit=5,
        )
        self.assertTrue(results)
        self.assertIn(
            "knowledge/developer/software-engineering-and-programming-comprehensive.md",
            [item["source"] for item in results],
        )

    def test_software_engineering_sources_are_rights_gated(self):
        import json
        from pathlib import Path

        manifest_path = Path(__file__).resolve().parents[1] / "knowledge" / "external-source-metadata.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        sources = [item for item in manifest["sources"] if "software_engineering" in item["topics"]]
        urls = {item["canonical_url"] for item in sources}
        self.assertGreaterEqual(len(sources), 20)
        self.assertIn("https://docs.python.org/3.12/tutorial/", urls)
        self.assertIn("https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control", urls)
        for item in sources:
            self.assertEqual(item["license_status"], "link_only")
            self.assertEqual(item["review_status"], "pending")
            self.assertFalse(item["metadata"]["content_stored"])
