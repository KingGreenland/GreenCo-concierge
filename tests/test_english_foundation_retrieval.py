import unittest

import greenco_knowledge_retrieval


ENGLISH_VOLUME = "knowledge/developer/english-language-foundation.md"


class EnglishFoundationRetrievalTests(unittest.TestCase):
    def test_english_volume_is_in_the_bundled_reference_index(self):
        paths = {row.get("path") for row in greenco_knowledge_retrieval.DOCUMENTS}
        self.assertIn(ENGLISH_VOLUME, paths)

    def test_language_query_returns_english_volume_with_provenance(self):
        results = greenco_knowledge_retrieval.search(
            "English language grammar vocabulary spelling reading writing",
            limit=5,
        )
        matching = [row for row in results if row.get("source") == ENGLISH_VOLUME]
        self.assertTrue(matching)
        self.assertTrue(matching[0].get("title"))
        self.assertTrue(matching[0].get("excerpt"))
        self.assertTrue(matching[0].get("matched_terms"))


if __name__ == "__main__":
    unittest.main()
