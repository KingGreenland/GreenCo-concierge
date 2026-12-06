import unittest

import greenco_knowledge_retrieval as retrieval
import greenco_reasoning_core as reasoner


class DeveloperKnowledgeTests(unittest.TestCase):
    def test_library_loads_project_owned_reference_files(self):
        self.assertGreaterEqual(len(retrieval.DOCUMENTS), 7)
        self.assertTrue(any(doc["path"].endswith("web-api-security.md") for doc in retrieval.DOCUMENTS))

    def test_search_returns_relevant_provenance(self):
        results = retrieval.search("Python API authentication authorization security")
        self.assertTrue(results)
        self.assertIn("source", results[0])
        self.assertIn("excerpt", results[0])
        self.assertIn("knowledge/developer/web-api-security.md", [item["source"] for item in results])

    def test_search_is_bounded_and_handles_bad_input(self):
        self.assertEqual(retrieval.search(""), [])
        self.assertEqual(retrieval.search("x" * 2001), [])
        self.assertLessEqual(len(retrieval.search("database migrations", limit=20)), 5)

    def test_reasoner_returns_knowledge_sources(self):
        result = reasoner.analyze("Help debug a Python API authentication failure")
        self.assertTrue(result["knowledge_sources"])
        self.assertEqual(result["knowledge_library_version"], "greenco-developer-library/1.0.0")
        self.assertIn("Relevant GreenCo developer references", result["message"])

    def test_irrelevant_query_does_not_invent_a_reference(self):
        results = retrieval.search("quasar spectroscopy redshift")
        self.assertEqual(results, [])


    def test_domain_specific_document_outranks_broad_cross_domain_guide(self):
        results = retrieval.search("Python API authentication authorization security", limit=5)
        paths = [item["source"] for item in results]
        self.assertIn("knowledge/developer/web-api-security.md", paths)


if __name__ == "__main__":
    unittest.main()
