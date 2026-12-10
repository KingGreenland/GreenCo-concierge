import unittest
from pathlib import Path
from unittest.mock import patch

import scripts.seed_us_business_knowledge as seed


class BusinessKnowledgeSeedTests(unittest.TestCase):
    def test_extracts_visible_text_and_ignores_script(self):
        html = "<html><title>Guide</title><body><h1>Business guide</h1><p>" + ("Useful official guidance. " * 30) + "</p><script>ignore this text</script></body></html>"
        result = seed.extract_visible_text(html)
        self.assertIn("Business guide", result)
        self.assertNotIn("ignore this text", result)

    def test_rejects_short_or_empty_pages(self):
        with self.assertRaises(seed.BusinessSourceError):
            seed.extract_visible_text("<html><body>tiny</body></html>")

    def test_local_loader_reads_reviewed_file_without_network(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = {"local_filename": "agency.html"}
            html = "<html><body><h1>Official guidance</h1><p>" + ("Useful local guidance. " * 30) + "</p></body></html>"
            (root / "agency.html").write_text(html, encoding="utf-8")
            with patch("urllib.request.urlopen", side_effect=AssertionError("network access forbidden")):
                text, method = seed.load_local_page(source, root)
        self.assertIn("Official guidance", text)
        self.assertEqual(method, "local_file")

    def test_local_loader_rejects_path_traversal(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "corpus"
            root.mkdir()
            (Path(tmp) / "outside.html").write_text("<p>" + ("guidance " * 100) + "</p>", encoding="utf-8")
            with self.assertRaises(seed.BusinessSourceError):
                seed.load_local_page({"local_filename": "../outside.html"}, root)

    def test_seed_manifest_has_safe_local_filenames(self):
        self.assertEqual(seed.ALLOWED_HOSTS, {"www.sba.gov", "www.irs.gov"})
        self.assertEqual(len(seed.SOURCES), 4)
        self.assertTrue(all(item["url"].startswith(("https://www.sba.gov/", "https://www.irs.gov/")) for item in seed.SOURCES))
        self.assertTrue(all(Path(item["local_filename"]).name == item["local_filename"] for item in seed.SOURCES))

    def test_network_fetch_entrypoint_is_removed(self):
        self.assertFalse(hasattr(seed, "fetch_page"))


if __name__ == "__main__":
    unittest.main()
