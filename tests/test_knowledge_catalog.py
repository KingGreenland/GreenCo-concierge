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

    def test_safe_catalog_fingerprint_rejects_symlinks(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "target.txt"
            target.write_text("safe catalog fixture")
            link = Path(tmp) / "link.txt"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks are unavailable in this test environment.")
            with self.assertRaisesRegex(ValueError, "file_unavailable_or_unsafe"):
                catalog._safe_file_fingerprint(link)

    def test_safe_catalog_fingerprint_enforces_size_limit_and_hashes_content(self):
        import hashlib
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "guide.md"
            raw = b"GreenCo catalog safe fingerprint"
            path.write_bytes(raw)
            digest, size, modified = catalog._safe_file_fingerprint(path)
            self.assertEqual(digest, hashlib.sha256(raw).hexdigest())
            self.assertEqual(size, len(raw))
            self.assertGreater(modified, 0)
            with self.assertRaisesRegex(ValueError, "file_unavailable_or_unsafe"):
                catalog._safe_file_fingerprint(path, max_bytes=2)

    def test_maintenance_is_explicitly_non_destructive(self):
        self.assertIn("never deletes", catalog.__doc__.lower())


if __name__ == "__main__":
    unittest.main()
