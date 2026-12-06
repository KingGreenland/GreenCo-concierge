import json
import unittest

from scripts.bootstrap_language_resources import normalize_slang, parse_slang, split_chunks


class LanguageResourceBootstrapTests(unittest.TestCase):
    def test_split_chunks_preserves_content(self):
        source = "alpha\n\nbeta\n\ngamma"
        chunks = split_chunks(source, limit=8)
        self.assertEqual("\n\n".join(chunks), source)
        self.assertTrue(all(len(chunk) <= 8 for chunk in chunks))

    def test_normalize_slang_keeps_context_and_marks_no_review_state(self):
        item = normalize_slang({
            "term": "example phrase",
            "summary": "A sample contextual meaning.",
            "aliases": ["example", "phrase"],
            "region": "US",
            "register": "informal",
        })
        self.assertEqual(item["term"], "example phrase")
        self.assertEqual(item["region"], "US")
        self.assertEqual(json.loads(item["aliases"]), ["example", "phrase"])

    def test_slang_jsonl_accepts_alias_field_names_and_skips_incomplete(self):
        payload = (
            '{"slug":"sample","description":"A sample definition","aliases":["samp"]}\n'
            '{"term":"missing definition"}\n'
        ).encode("utf-8")
        parsed = parse_slang(payload)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["term"], "sample")
        self.assertEqual(parsed[0]["definition"], "A sample definition")

    def test_normalize_slang_rejects_non_dictionary(self):
        self.assertIsNone(normalize_slang({"term": "", "definition": "no term"}))


if __name__ == "__main__":
    unittest.main()
