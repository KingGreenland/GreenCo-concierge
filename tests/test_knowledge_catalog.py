import unittest
from unittest.mock import patch

import greenco_knowledge_catalog as catalog
import greenco_knowledge_matrix as matrix


class KnowledgeCatalogTests(unittest.TestCase):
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

    def test_duplicate_comparison_reads_and_compares_full_file_contents(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            canonical = Path(directory) / "canonical.md"
            duplicate = Path(directory) / "duplicate.md"
            canonical.write_bytes(b"same complete source content")
            duplicate.write_bytes(b"same complete source content")
            exact = catalog._compare_files_exact(canonical, duplicate)
            self.assertTrue(exact["verified"])
            self.assertEqual(exact["reason"], "exact_byte_match")
            duplicate.write_bytes(b"same prefix but a different revision")
            different = catalog._compare_files_exact(canonical, duplicate)
            self.assertFalse(different["verified"])
            self.assertEqual(different["reason"], "content_differs")

    def test_duplicate_comparison_read_failure_is_not_verified(self):
        from pathlib import Path
        result = catalog._compare_files_exact(Path("/missing/canonical"), Path("/missing/duplicate"))
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "read_failed")

    def test_catalog_routes_verified_duplicate_cleanup_as_separate_operation(self):
        job = {"work_order_id": "catalog-cleanup-test",
               "payload": {"operation": "cleanup_verified_duplicate_files", "delete_verified": False}}
        with patch.object(catalog, "cleanup_verified_duplicate_files", return_value={
            "complete": True, "verified_duplicates": 1, "deleted_files": 0,
        }) as cleanup:
            result = matrix.build_worker_adapter()(job)
        self.assertTrue(result["verified"])
        cleanup.assert_called_once_with(limit=100, delete_verified=False)

    def test_duplicate_cleanup_rejects_non_boolean_deletion_confirmation(self):
        with self.assertRaises(ValueError):
            catalog.cleanup_verified_duplicate_files(delete_verified="false")
        with self.assertRaises(ValueError):
            catalog.handle_operation({
                "work_order_id": "invalid-cleanup-confirmation",
                "payload": {"operation": "cleanup_verified_duplicate_files", "delete_verified": "false"},
            })

    def test_scan_only_flags_hash_candidates_without_superseding_documents(self):
        from pathlib import Path
        import inspect
        source = inspect.getsource(catalog.scan_files)
        self.assertIn("exact_duplicate_candidate_detected", source)
        self.assertNotIn("UPDATE knowledge_documents SET document_status='superseded'", source)
        self.assertIn("comparison_required", source)

    def test_maintenance_requires_explicit_verified_cleanup(self):
        self.assertIn("hash matches are", catalog.__doc__.lower())
        self.assertIn("byte-for-byte", catalog.cleanup_verified_duplicate_files.__doc__.lower())
        self.assertIn("delete_verified=false", catalog.cleanup_verified_duplicate_files.__doc__.lower())



if __name__ == "__main__":
    unittest.main()
