import unittest
from unittest.mock import patch

import database
import greenco_knowledge_catalog as catalog
import greenco_knowledge_matrix as matrix


class KnowledgeCatalogTests(unittest.TestCase):
    def test_read_only_database_allowlist_covers_librarian_catalog_tables_only(self):
        expected = {
            ("public", "knowledge_sources"),
            ("public", "knowledge_documents"),
            ("public", "knowledge_chunks"),
            ("public", "knowledge_jurisdictions"),
            ("public", "knowledge_catalog_nodes"),
            ("public", "knowledge_catalog_aliases"),
            ("public", "knowledge_catalog_document_links"),
            ("public", "knowledge_file_registry"),
            ("public", "knowledge_maintenance_events"),
        }
        self.assertEqual(database.MATRIX_READ_TABLES, frozenset(expected))

    def test_verify_catalog_schema_checks_all_allowlisted_tables_read_only(self):
        statements = []
        class Cursor:
            def __init__(self, row):
                self.row = row
            def fetchone(self):
                return self.row
        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                return Cursor({"relation": args[0]})
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(matrix, "require_clone_owner"), patch.object(
            database, "matrix_read_only_enabled", return_value=True
        ), patch.object(database, "matrix_read_only_connection", side_effect=connection):
            result = catalog.verify_catalog_schema()
        self.assertTrue(result["ready"])
        self.assertTrue(result["read_only"])
        self.assertEqual(set(result["checked_tables"]), {name for schema, name in database.MATRIX_READ_TABLES})
        self.assertEqual(len(statements), len(database.MATRIX_READ_TABLES))

    def test_catalog_tree_reads_through_read_only_connection(self):
        class Cursor:
            def fetchall(self):
                return [
                    {"node_id": "root", "parent_id": None, "node_type": "domain",
                     "slug": "physics", "title": "Physics", "description": "Physics", "status": "active"},
                    {"node_id": "child", "parent_id": "root", "node_type": "category",
                     "slug": "mechanics", "title": "Mechanics", "description": "Mechanics", "status": "active"},
                ]
        class Connection:
            def execute(self, sql, args=None):
                return Cursor()
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(catalog, "verify_catalog_schema"), patch.object(
            database, "matrix_read_only_connection", side_effect=connection
        ):
            tree = catalog.catalog_tree()
        self.assertEqual(tree[0]["slug"], "physics")
        self.assertEqual(tree[0]["children"][0]["slug"], "mechanics")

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

    def test_science_taxonomy_has_topic_rules_for_core_disciplines(self):
        cases = {
            "physics": "theoretical physics quantum mechanics thermodynamics",
            "astronomy_astrophysics": "astronomy astrophysics cosmology stellar evolution",
            "space_planetary_science": "planetary science orbital mechanics space weather",
            "chemistry": "organic chemistry spectroscopy chemical reactions",
            "biology_life_sciences": "cell biology evolution microbiology",
            "genetics_genomics": "genetics genomics DNA RNA bioinformatics",
            "scientific_programming": "scientific programming numerical simulation",
            "critical_thinking": "critical thinking falsifiability competing hypotheses",
        }
        for expected, text in cases.items():
            with self.subTest(expected=expected):
                self.assertTrue(any(item["category"] == expected for item in catalog.category_suggestions(text)))

    def test_open_section_returns_only_approved_active_linked_documents(self):
        section = {
            "node_id": "section-1", "parent_id": None, "node_type": "domain",
            "slug": "physics", "title": "Physics", "description": "Physics",
            "status": "active",
        }
        document = {
            "document_id": "doc-1", "title": "Physics foundations",
            "source_url": "greenco://clone/library/knowledge/developer/physics.md",
            "publisher": "GreenCo Global", "authority_level": "primary",
            "review_status": "approved", "license_status": "internal",
            "language_code": "en", "content_sha256": "a" * 64,
            "content_chars": 1200, "excerpt": "Newtonian mechanics and physical models",
        }

        class Cursor:
            def __init__(self, row=None, rows=None):
                self.row = row
                self.rows = rows or []
            def fetchone(self):
                return self.row
            def fetchall(self):
                return self.rows

        statements = []
        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                if "FROM knowledge_catalog_nodes WHERE slug=%s" in sql:
                    return Cursor(row=section)
                if "WITH RECURSIVE section_tree" in sql:
                    return Cursor(rows=[document])
                raise AssertionError("Unexpected SQL while opening a section")

        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()

        with patch.object(catalog, "verify_catalog_schema"), patch.object(
            catalog.database, "matrix_read_only_connection", side_effect=connection
        ):
            result = catalog.open_section("Physics")
        self.assertTrue(result["opened"])
        self.assertEqual(result["section"]["slug"], "physics")
        self.assertEqual(result["document_count"], 1)
        self.assertEqual(result["documents"][0]["source_url"], document["source_url"])
        self.assertTrue(any("license_status IN ('approved_storage','public_domain','internal')" in sql for sql in statements))

    def test_catalog_search_excludes_link_only_and_restricted_source_content(self):
        statements = []
        class Cursor:
            def fetchall(self):
                return []
        class Connection:
            def execute(self, sql, args=None):
                statements.append(sql)
                return Cursor()
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(catalog, "verify_catalog_schema"), patch.object(
            catalog.database, "matrix_read_only_connection", side_effect=connection
        ):
            self.assertEqual(catalog.search_catalog("knowledge retrieval"), [])
        self.assertTrue(any(
            "license_status IN ('approved_storage','public_domain','internal')" in sql
            for sql in statements
        ))

    def test_exact_duplicate_detection_requires_matching_hash_size_and_bytes(self):
        digest = __import__("hashlib").sha256(b"same content").hexdigest()
        records = [
            {"file_id": "a", "relative_path": "knowledge/a.md", "sha256": digest, "size_bytes": 12},
            {"file_id": "b", "relative_path": "knowledge/b.md", "sha256": digest, "size_bytes": 12},
            {"file_id": "c", "relative_path": "knowledge/c.md", "sha256": digest, "size_bytes": 12},
        ]
        contents = {
            "knowledge/a.md": b"same content",
            "knowledge/b.md": b"same content",
            "knowledge/c.md": b"other content",
        }
        result = catalog._compare_exact_duplicate_files(records, contents.__getitem__)
        self.assertEqual(len(result["duplicate_pairs"]), 1)
        self.assertEqual(result["duplicate_pairs"][0]["file_id"], "b")
        self.assertEqual(result["duplicate_pairs"][0]["duplicate_of"], "a")
        self.assertEqual(result["hash_mismatches"], ["knowledge/c.md"])
        self.assertEqual(result["unreadable"], [])
        self.assertEqual(set(contents), {item["relative_path"] for item in records})

    def test_open_section_rejects_unknown_or_invalid_section(self):
        with self.assertRaisesRegex(ValueError, "valid section slug"):
            catalog.open_section("")
        class Cursor:
            def fetchone(self):
                return None
        class Connection:
            def execute(self, sql, args=None):
                return Cursor()
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(catalog, "verify_catalog_schema"), patch.object(
            catalog.database, "matrix_read_only_connection", side_effect=connection
        ):
            with self.assertRaisesRegex(ValueError, "not found"):
                catalog.open_section("missing-section")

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

    def test_worker_routes_open_section(self):
        job = {"work_order_id": "catalog-open-section-test", "payload": {"operation": "open_section", "slug": "physics"}}
        with patch.object(catalog, "open_section", return_value={"opened": True, "document_count": 2}):
            result = matrix.build_worker_adapter()(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "knowledge_catalog_open_section")
        self.assertTrue(result["result"]["opened"])

    def test_worker_routes_subcategory_discovery(self):
        job = {"work_order_id": "catalog-subcategory-test", "payload": {"operation": "find_subcategories", "query": "network"}}
        with patch.object(catalog, "find_subcategories", return_value=[{"slug": "networking"}]):
            result = matrix.build_worker_adapter()(job)
        self.assertTrue(result["verified"])
        self.assertEqual(result["result"][0]["slug"], "networking")

    def test_worker_keeps_unknown_operations_closed(self):
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.build_worker_adapter()({"work_order_id": "bad", "payload": {"operation": "delete_all_files"}})


    def test_category_activation_requires_owner_identity_and_approval_reference(self):
        with self.assertRaisesRegex(ValueError, "approving owner"):
            catalog.create_category("New language section", approve=True)
        with self.assertRaisesRegex(ValueError, "approval reference"):
            catalog.create_category("New language section", approve=True, approved_by="owner")

    def test_category_activation_requires_matching_work_order_audit(self):
        class Cursor:
            def fetchone(self):
                return None
        class Connection:
            def execute(self, sql, args=None):
                if "FROM concierge_work_order_approval_audit" in sql:
                    return Cursor()
                raise AssertionError("category writes must not run without an approval record")
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(catalog, "ensure_schema"), patch.object(
            catalog.database, "connection", side_effect=connection
        ):
            with self.assertRaisesRegex(PermissionError, "approved work-order audit"):
                catalog.create_category(
                    "New language section", approve=True, approved_by="owner",
                    approval_ref="00000000-0000-4000-8000-000000000001",
                )

    def test_category_proposal_stays_proposed_without_owner_approval(self):
        class Cursor:
            def __init__(self, row=None):
                self.row = row
            def fetchone(self):
                return self.row
        class Connection:
            def execute(self, sql, args=None):
                if "WHERE slug=%s AND status='active'" in sql:
                    return Cursor()
                if "WHERE parent_id IS NOT DISTINCT FROM" in sql:
                    return Cursor()
                if "INSERT INTO knowledge_catalog_nodes" in sql:
                    return Cursor({
                        "node_id": "node-2", "slug": "language-tools",
                        "title": "Language Tools", "node_type": "category",
                        "status": "proposed",
                    })
                raise AssertionError("unexpected SQL in category proposal test")
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(catalog, "ensure_schema"), patch.object(
            catalog.database, "connection", side_effect=connection
        ), patch.object(catalog, "_event") as event:
            result = catalog.create_category(
                "Language Tools", requested_by="greenco-librarian"
            )
        self.assertEqual(result["status"], "proposed")
        self.assertEqual(result["slug"], "language-tools")
        event.assert_called_once()
        self.assertEqual(event.call_args.args[1], "category_proposed")

    def test_owner_approval_activates_an_existing_category_proposal(self):
        class Cursor:
            def __init__(self, row=None):
                self.row = row
            def fetchone(self):
                return self.row
        class Connection:
            def execute(self, sql, args=None):
                if "FROM concierge_work_order_approval_audit" in sql:
                    return Cursor({"approval_id": "approval-1"})
                if "WHERE slug=%s AND status='active'" in sql:
                    return Cursor()
                if "WHERE parent_id IS NOT DISTINCT FROM" in sql:
                    return Cursor({
                        "node_id": "node-2", "slug": "language-tools",
                        "title": "Language Tools", "node_type": "category",
                        "status": "proposed",
                    })
                if "UPDATE knowledge_catalog_nodes SET title=" in sql:
                    return Cursor()
                raise AssertionError("unexpected SQL in category activation test")
        from contextlib import contextmanager
        @contextmanager
        def connection():
            yield Connection()
        with patch.object(catalog, "ensure_schema"), patch.object(
            catalog.database, "connection", side_effect=connection
        ), patch.object(catalog, "_event") as event:
            result = catalog.create_category(
                "Language Tools", approve=True, approved_by="owner",
                approval_ref="00000000-0000-4000-8000-000000000001",
            )
        self.assertEqual(result["status"], "active")
        self.assertEqual(result["slug"], "language-tools")
        self.assertEqual(event.call_args.args[1], "category_activated")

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
            patch.object(catalog.database, "connection", side_effect=connection),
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

        with (
            patch.object(catalog, "ensure_schema"),
            patch.object(catalog.database, "connection", side_effect=connection),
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

        with (
            patch.object(catalog, "ensure_schema"),
            patch.object(catalog.database, "connection", side_effect=connection),
        ):
            with self.assertRaisesRegex(ValueError, "active child"):
                catalog.retire_category(
                    "ai-agent-engineering", approved_by="owner",
                    approval_ref="00000000-0000-4000-8000-000000000001",
                )

    def test_retention_preview_is_read_only_and_never_authorizes_deletion(self):
        from contextlib import contextmanager
        statements = []
        class Cursor:
            def fetchall(self):
                return [
                    {"file_id": "f1", "relative_path": "knowledge/duplicate.md",
                     "file_status": "duplicate", "sha256": "a" * 64, "size_bytes": 120,
                     "last_seen_at": "2026-01-01T00:00:00+00:00",
                     "metadata": {"retention_class": "transient"},
                     "document_status": None, "review_status": None},
                    {"file_id": "f2", "relative_path": "knowledge/held.md",
                     "file_status": "quarantined", "sha256": "b" * 64, "size_bytes": 200,
                     "last_seen_at": "2025-01-01T00:00:00+00:00",
                     "metadata": {"legal_hold": True},
                     "document_status": None, "review_status": None},
                ]
        class Connection:
            def execute(self, statement, args=None):
                statements.append((statement, args))
                return Cursor()
        @contextmanager
        def reader():
            yield Connection()
        with patch.object(catalog, "verify_catalog_schema"), patch.object(
            catalog.database, "matrix_read_only_connection", side_effect=reader
        ):
            result = catalog.preview_retention_candidates(older_than_days=90, limit=10)
        self.assertEqual(result["mode"], "read_only_dry_run")
        self.assertEqual(result["candidate_count"], 2)
        self.assertEqual(result["candidates"][0]["classification"], "human_review_required")
        self.assertEqual(result["candidates"][1]["classification"], "protected_hold")
        self.assertTrue(all(item["safe_to_delete"] is False for item in result["candidates"]))
        self.assertFalse(result["deletion_authorized"])
        self.assertFalse(result["deletion_performed"])
        self.assertTrue(statements[0][0].lstrip().startswith("SELECT"))
        self.assertEqual(statements[0][1], (90, 10))

    def test_retention_preview_rejects_invalid_limits(self):
        with self.assertRaises(ValueError):
            catalog.preview_retention_candidates(older_than_days=True)
        with self.assertRaises(ValueError):
            catalog.preview_retention_candidates(limit=0)

    def test_maintenance_is_explicitly_non_destructive(self):
        self.assertIn("never deletes", catalog.__doc__.lower())


if __name__ == "__main__":
    unittest.main()
