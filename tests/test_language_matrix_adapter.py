import unittest
from unittest.mock import patch

from language_ai import matrix_adapter


class LanguageMatrixAdapterTests(unittest.TestCase):
    @patch("language_ai.matrix_adapter.librarian.retrieve_approved_source")
    def test_vocabulary_lookup_uses_shared_matrix_and_filters_webster(self, search):
        search.return_value = {"results": [{"title": "Webster entry", "source": matrix_adapter.WEBSTER_SOURCE_URL}], "result_count": 1}
        result = matrix_adapter.lookup_vocabulary("gravity", limit=2)
        self.assertEqual(result["result_count"], 1)
        self.assertEqual(result["results"][0]["title"], "Webster entry")
        search.assert_called_once_with("gravity", source_url=matrix_adapter.WEBSTER_SOURCE_URL, requester="greenco-language-ai", limit=2)

    @patch("language_ai.matrix_adapter.librarian.retrieve_approved_source")
    def test_slang_lookup_does_not_expose_non_slang_sources(self, search):
        search.return_value = {"results": [{"title": "Slang entry", "source": matrix_adapter.SLANGLANE_SOURCE_URL}], "result_count": 1}
        result = matrix_adapter.lookup_slang("cool", limit=1)
        self.assertEqual(result["result_count"], 1)
        self.assertEqual(result["results"][0]["title"], "Slang entry")
        search.assert_called_once_with("cool", source_url=matrix_adapter.SLANGLANE_SOURCE_URL, requester="greenco-language-ai", limit=1)

    def test_invalid_detection_input_is_rejected_before_model_load(self):
        with self.assertRaises(ValueError):
            matrix_adapter.detect_language(" ")
        with self.assertRaises(ValueError):
            matrix_adapter.detect_language("hello", top_k=0)

    @patch("language_ai.matrix_adapter._load_model")
    def test_language_detection_returns_candidates_not_translation(self, load_model):
        class FakeModel:
            def predict(self, text, k):
                self.asserted_text = text
                return (("__label__eng", "__label__fra"), (0.91, 0.04))
        load_model.return_value = FakeModel()
        result = matrix_adapter.detect_language("Hello there, how are you?")
        self.assertEqual(result["detected_language"], "eng")
        self.assertFalse(result["translation_performed"])
        self.assertFalse(result["identity_or_location_inference"])
        self.assertFalse(result["low_confidence"])


if __name__ == "__main__":
    unittest.main()
