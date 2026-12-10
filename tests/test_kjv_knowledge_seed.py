import unittest
from unittest.mock import patch

import scripts.seed_kjv_knowledge as seed


class KJVKnowledgeSeedTests(unittest.TestCase):
    def test_git_blob_fingerprint_is_stable(self):
        self.assertEqual(seed.git_blob_sha1(b"test corpus\n"), "25ae467267d76c7837dd000678af1f76164398a8")

    def test_parser_groups_verses_by_book_and_checks_completeness(self):
        corpus = (
            "KJV\n"
            "Genesis 1:1\tIn the beginning God created the heaven and the earth.\n"
            "Genesis 1:2\tAnd the earth was without form.\n"
            "Exodus 1:1\tNow these are the names.\n"
        )
        books = seed.parse_kjv_text(corpus, expected_books=2, expected_verses=3)
        self.assertEqual(list(books), ["Genesis", "Exodus"])
        self.assertEqual(len(books["Genesis"]), 2)
        self.assertIn("Exodus 1:1", books["Exodus"][0])

    def test_parser_rejects_incomplete_corpus(self):
        with self.assertRaises(seed.KJVSeedError):
            seed.parse_kjv_text("Genesis 1:1\tIn the beginning.", expected_books=66, expected_verses=31102)

    def test_local_corpus_loader_works_without_network(self):
        import tempfile
        from pathlib import Path
        raw = b"test corpus\\n"
        with tempfile.TemporaryDirectory() as tmp:
            corpus = Path(tmp) / "corpus.txt"
            corpus.write_bytes(raw)
            with patch.object(seed, "EXPECTED_GIT_BLOB_SHA1", seed.git_blob_sha1(raw)):
                with patch("urllib.request.urlopen", side_effect=AssertionError("network access forbidden")):
                    loaded, fingerprint = seed.load_local_corpus(corpus)
        self.assertEqual(loaded, raw)
        self.assertEqual(fingerprint, seed.git_blob_sha1(raw))

    def test_download_entrypoint_is_removed(self):
        self.assertFalse(hasattr(seed, "download_corpus"))

    @patch.dict("os.environ", {"GREENCO_KJV_LICENSE_JURISDICTION": "GB"})
    def test_seed_refuses_non_us_rights_scope(self):
        with self.assertRaises(seed.KJVSeedError):
            seed.seed()


if __name__ == "__main__":
    unittest.main()
