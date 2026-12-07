import unittest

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

    def test_direct_network_fetch_is_disabled_until_connection_checker_is_integrated(self):
        for url in (
            "https://example.com/fake",
            "https://www.sba.gov/counseling/plan-your-business/",
        ):
            with self.subTest(url=url), self.assertRaisesRegex(
                seed.BusinessSourceError, "Direct urllib acquisition is disabled"
            ):
                seed.fetch_page({"url": url, "title": "candidate"})

    def test_manifest_contains_only_allowlisted_hosts(self):
        for item in seed.SOURCES:
            self.assertIn(seed.urlparse(item["url"]).hostname, seed.ALLOWED_HOSTS)


if __name__ == "__main__":
    unittest.main()
