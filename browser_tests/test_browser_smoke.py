import os
import unittest

from playwright.sync_api import sync_playwright


BASE_URL = os.environ.get("GREENCO_BASE_URL", "http://127.0.0.1:10000")


class BrowserSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 1365, "height": 900})
        self.page.on("pageerror", lambda error: self.fail(f"Browser JavaScript error: {error}"))

    def tearDown(self):
        self.page.close()

    def test_homepage_renders_and_primary_navigation_works(self):
        response = self.page.goto(BASE_URL, wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.assertTrue(self.page.title())
        self.assertTrue(self.page.locator("body").inner_text().strip())
        links = self.page.locator("a[href]")
        self.assertGreater(links.count(), 0)
        hrefs = [href for href in links.evaluate_all("(els) => els.map(a => a.getAttribute('href'))") if href]
        self.assertTrue(any(href.startswith("/business-operations") for href in hrefs))
        self.assertTrue(any(href.startswith("/member") for href in hrefs))

    def test_public_pages_load_without_server_errors(self):
        paths = [
            "/", "/products", "/business-operations", "/member", "/game-creator",
            "/advanced-bidding", "/privacy", "/terms", "/greenmail",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.page.goto(BASE_URL + path, wait_until="domcontentloaded")
                self.assertIsNotNone(response)
                self.assertEqual(response.status, 200, f"{path} returned {response.status}")
                self.assertTrue(self.page.locator("body").inner_text().strip())

    def test_mobile_viewport_has_no_horizontal_overflow(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(BASE_URL, wait_until="networkidle")
        dimensions = self.page.evaluate(
            "() => ({width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth})"
        )
        self.assertLessEqual(dimensions["scroll"], dimensions["width"] + 2)

    def test_health_and_status_endpoints_are_available(self):
        for path in ("/health", "/api/status"):
            response = self.page.request.get(BASE_URL + path)
            self.assertEqual(response.status, 200)
            payload = response.json()
            self.assertEqual(payload.get("status"), "ok")
            self.assertIn("capabilities", payload)
            self.assertIn("security", payload)


if __name__ == "__main__":
    unittest.main()
