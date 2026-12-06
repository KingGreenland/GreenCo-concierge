import hashlib
import json
import unittest
from unittest.mock import patch

from scripts.bootstrap_language_resources import (
    normalize_slang,
    parse_slang,
    source_version,
    split_documents,
)


class LanguageResourceBootstrapTests(unittest.TestCase):
    def test_split_documents_preserves_all_source_text(self):
        source = ("alpha beta gamma\n" * 500) + "ending"
        chunks = split_documents(source, limit=1000)
        self.assertGreater(len(chunks), 1)
        self.assertEqual("".join(chunks), source)
        self.assertTrue(all(len(chunk) <= 1000 for chunk in chunks))

    def test_empty_document_has_no_chunks(self):
        self.assertEqual(split_documents(""), [])

    def test_normalize_slang_keeps_context_and_aliases(self):
        item = normalize_slang({
            "term": "example phrase",
            "summary": "A sample contextual meaning.",
            "aliases": ["example", "phrase"],
            "region": "US",
            "register": "informal",
            "maturity": "SFW",
        })
        self.assertEqual(item["term"], "example phrase")
        self.assertEqual(item["region"], "US")
        self.assertEqual(item["register"], "informal")
        self.assertEqual(item["maturity"], "SFW")
        self.assertEqual(item["aliases"], ["example", "phrase"])

    def test_slang_jsonl_accepts_known_field_variants_and_skips_incomplete(self):
        payload = (
            '{"slug":"sample","description":"A sample definition","aliases":["samp"]}\n'
            '{"term":"missing definition"}\n'
        ).encode("utf-8")
        parsed = parse_slang(payload)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["term"], "sample")
        self.assertEqual(parsed[0]["definition"], "A sample definition")

    def test_slang_jsonl_rejects_malformed_records(self):
        with self.assertRaisesRegex(ValueError, "malformed"):
            parse_slang(b'{"term":"ok","definition":"fine"}\nnot-json\n')

    def test_slang_jsonl_rejects_empty_or_unusable_dataset(self):
        with self.assertRaisesRegex(ValueError, "no usable"):
            parse_slang(b'{"term":"missing definition"}\n')

    def test_source_version_is_checksum_based(self):
        data = b"versioned test source"
        self.assertEqual(source_version(data), "sha256:" + hashlib.sha256(data).hexdigest()[:20])

    @patch("scripts.bootstrap_language_resources.matrix.register_source")
    def test_resource_registration_uses_existing_matrix_registry(self, register_source):
        register_source.return_value = {"source_id": "00000000-0000-0000-0000-000000000001"}
        from scripts.bootstrap_language_resources import register_matrix_source
        result = register_matrix_source(
            "webster", b"test dictionary",
            review_status="approved", license_status="public_domain",
        )
        self.assertEqual(result["source_id"], "00000000-0000-0000-0000-000000000001")
        kwargs = register_source.call_args.kwargs
        self.assertEqual(kwargs["license_status"], "public_domain")
        self.assertEqual(kwargs["review_status"], "approved")
        self.assertTrue(kwargs["canonical_url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
