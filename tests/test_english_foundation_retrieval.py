import os
import unittest
from unittest.mock import patch

import greenco_knowledge_retrieval
import greenco_agent_knowledge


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

    def test_local_fallback_is_used_when_dedicated_matrix_reader_is_unavailable(self):
        env = {
            "RENDER_SERVICE_ID": greenco_agent_knowledge.CLONE_SERVICE_ID,
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        }
        with (
            patch.dict(os.environ, env),
            patch("database.matrix_read_only_enabled", return_value=False),
            patch("greenco_knowledge_client.retrieve_for_agent") as matrix_retrieve,
        ):
            result = greenco_agent_knowledge.draw_for_agent(
                "greenco-concierge-evolution-test",
                "English language grammar vocabulary spelling reading writing",
                limit=5,
            )

        self.assertEqual(result.get("retrieval_mode"), "bundled_local_reference")
        self.assertEqual(result.get("knowledge_state"), "available")
        self.assertTrue(any(row.get("source") == ENGLISH_VOLUME for row in result.get("results", [])))
        matrix_retrieve.assert_not_called()


if __name__ == "__main__":
    unittest.main()
