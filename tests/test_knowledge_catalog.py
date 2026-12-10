import unittest
from unittest.mock import patch

import greenco_knowledge_catalog as catalog
import greenco_knowledge_matrix as matrix


class KnowledgeCatalogTests(unittest.TestCase):
    def setUp(self):
        self.owner_env = patch.dict("os.environ", {
            "RENDER_SERVICE_ID": matrix.CLONE_MATRIX_OWNER_SERVICE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
        })
        self.owner_env.start()
        self.addCleanup(self.owner_env.stop)

    def test_category_engine_returns_explainable_ranked_suggestions(self):
        results = catalog.category_suggestions(
            "Configure PostgreSQL database indexes and network DNS security"
        )
        self.assertTrue(results)
        self.assertEqual(results, sorted(results, key=lambda x: (-x["confidence"], x["category"])))
        self.assertTrue(any(x["category"] == "database_information" for x in results))
        self.assertTrue(all(x["matched_rules"] for x in results))

    def test_seed_taxonomy_covers_every_knowledge_domain(self):
        self.assertEqual(set(catalog.SEED_CATEGORIES), {key for key, _ in matrix.TOPICS})
        self.assertTrue(all(len(categories) >= 3 for categories in catalog.SEED_CATEGORIES.values()))
        self.assertEqual(set(catalog.SEED_SUBCATEGORY_PAIRS), {key for key, _ in matrix.TOPICS})
        self.assertTrue(all(len(pair) >= 2 for pair in catalog.SEED_SUBCATEGORY_PAIRS.values()))

    def test_knowledge_catalog_terms_have_a_records_category(self):
        results = catalog.category_suggestions("knowledge catalog metadata and retention")
        self.assertTrue(any(item["category"] == "records_cataloging" for item in results))

    def test_requested_subject_domains_have_classification_rules(self):
        cases = {
            "safety_quality_environment": "machine guarding lockout hazardous energy",
            "accounting_ledger": "ledger reconciliation cash flow",
            "writing_communication": "technical writing plain language",
            "customer_delivery": "customer acceptance criteria handoff",
            "greenco_domain": "recycling campus material recovery",
        }
        for expected, text in cases.items():
            with self.subTest(expected=expected):
                results = catalog.category_suggestions(text)
                self.assertTrue(any(item["category"] == expected for item in results))

    def test_long_document_classification_keeps_opening_and_closing_sections(self):
        text = "database information " + ("x" * 25000) + " networking dns"
        sample = catalog._classification_sample(text)
        self.assertLessEqual(len(sample), catalog.MAX_CLASSIFICATION_TEXT)
        self.assertIn("database information", sample)
        self.assertIn("networking dns", sample)

    def test_json_metadata_is_a_supported_catalog_file_kind(self):
        self.assertIn("json", catalog.SUPPORTED_FILE_KINDS)

    def test_category_engine_handles_empty_and_invalid_input(self):
        self.assertEqual(catalog.category_suggestions(""), [])
        self.assertEqual(catalog.category_suggestions(None), [])
        self.assertEqual(catalog.category_suggestions("x" * 20001), [])

    def test_category_slug_is_stable(self):
        self.assertEqual(catalog._slug("Network Administration & IP"), "network-administration-ip")

    def test_worker_routes_catalog_operations(self):
        job = {"work_order_id": "catalog-test", "payload": {"operation": "category_suggestions", "text": "PostgreSQL database"}}
        result = matrix.build_worker_adapter()(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "knowledge_catalog_category_suggestions")
        self.assertTrue(result["result"])

    def test_worker_routes_subcategory_discovery(self):
        job = {"work_order_id": "catalog-subcategory-test", "payload": {"operation": "find_subcategories", "query": "network"}}
        with patch.object(catalog, "find_subcategories", return_value=[{"slug": "networking"}]):
            result = matrix.build_worker_adapter()(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["result"][0]["slug"], "networking")

    def test_worker_keeps_unknown_operations_closed(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.build_worker_adapter()({"work_order_id": "bad", "payload": {"operation": "delete_all_files"}})


    def test_retire_category_requires_owner_approval_reference(self):
        with self.assertRaisesRegex(ValueError, "approving owner"):
            catalog.retire_category("ai-agent-engineering", approved_by="", approval_ref="approval-1")

    def test_retire_category_requires_matching_work_order_approval_audit(self):
        class Cursor:
            def fetchone(self):
                return None
        class Connection:
            def execute(self, sql, args=None):
                if "FROM concierge_work_order_approval_audit" in sql:
                    return Cursor()
                return Cursor()
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with (
            patch.object(catalog, "ensure_schema"),
            patch.object(matrix, "require_matrix_writer"),
            patch.object(catalog.database, "approval_audit_reader_database_url", return_value="postgres://approval-reader"),
            patch.object(catalog.database, "approval_audit_reader_connection", side_effect=connection),
            patch.object(catalog.database, "matrix_writer_connection") as writer,
        ):
            with self.assertRaisesRegex(PermissionError, "approved work-order audit"):
                catalog.retire_category(
                    "ai-agent-engineering", approved_by="owner",
                    approval_ref="00000000-0000-4000-8000-000000000001",
                )
    def test_retire_category_is_non_destructive_and_audited(self):
        statements = []

        class Cursor:
            def __init__(self, rows=None, row=None):
                self.rows = rows or []
                self.row = row
            def fetchall(self):
                return self.rows
            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                if "FROM concierge_work_order_approval_audit" in sql:
                    return Cursor(row={"approval_id": 1})
                if "SELECT node_id::text AS node_id,node_type,title,status" in sql:
                    return Cursor(rows=[{"node_id": "node-1", "node_type": "category", "title": "AI Engineering", "status": "active"}])
                if "SELECT COUNT(*) AS n FROM knowledge_catalog_nodes" in sql:
                    return Cursor(row={"n": 0})
                return Cursor()

        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()

        @contextmanager
        def approval_connection():
            yield Connection()
        with (
            patch.object(catalog, "ensure_schema"),
            patch.object(matrix, "require_matrix_writer"),
            patch.object(catalog.database, "approval_audit_reader_database_url", return_value="postgres://approval-reader"),
            patch.object(catalog.database, "approval_audit_reader_connection", side_effect=approval_connection),
            patch.object(catalog.database, "matrix_writer_connection", side_effect=connection),
            patch.object(catalog, "_event") as event,
        ):
            result = catalog.retire_category(
                "ai-agent-engineering", approved_by="owner",
                approval_ref="00000000-0000-4000-8000-000000000001", requested_by="owner",
            )
        self.assertEqual(result["status"], "retired")
        self.assertFalse(result["physical_delete"])
        self.assertTrue(any("UPDATE knowledge_catalog_nodes SET status='retired'" in sql for sql, _ in statements))
        self.assertFalse(any("DELETE FROM" in sql for sql, _ in statements))
        event.assert_called_once()
        self.assertEqual(event.call_args.args[1], "category_retired")

    def test_retire_category_rejects_active_children(self):
        class Cursor:
            def __init__(self, rows=None, row=None):
                self.rows = rows or []
                self.row = row
            def fetchall(self):
                return self.rows
            def fetchone(self):
                return self.row

        class Connection:
            def execute(self, sql, args=None):
                if "FROM concierge_work_order_approval_audit" in sql:
                    return Cursor(row={"approval_id": 1})
                if "SELECT node_id::text AS node_id,node_type,title,status" in sql:
                    return Cursor(rows=[{"node_id": "node-1", "node_type": "category", "title": "AI Engineering", "status": "active"}])
                if "SELECT COUNT(*) AS n FROM knowledge_catalog_nodes" in sql:
                    return Cursor(row={"n": 1})
                return Cursor()

        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()

        @contextmanager
        def approval_connection():
            yield Connection()
        with (
            patch.object(catalog, "ensure_schema"),
            patch.object(matrix, "require_matrix_writer"),
            patch.object(catalog.database, "approval_audit_reader_database_url", return_value="postgres://approval-reader"),
            patch.object(catalog.database, "approval_audit_reader_connection", side_effect=approval_connection),
            patch.object(catalog.database, "matrix_writer_connection", side_effect=connection),
        ):
            with self.assertRaisesRegex(ValueError, "active child"):
                catalog.retire_category(
                    "ai-agent-engineering", approved_by="owner",
                    approval_ref="00000000-0000-4000-8000-000000000001",
                )

    def test_maintenance_is_explicitly_non_destructive(self):
        self.assertIn("never deletes", catalog.__doc__.lower())



    def test_catalog_writes_are_rejected_outside_clone_owner(self):
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
            "GREENCO_MATRIX_OWNER": "read_only",
        }):
            with patch.object(catalog, "ensure_schema") as ensure:
                with self.assertRaises(matrix.KnowledgeMatrixError):
                    catalog.create_category("Master-only category")
                ensure.assert_not_called()

if __name__ == "__main__":
    unittest.main()
