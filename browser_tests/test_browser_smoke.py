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
        for workspace in ("/programs", "/creator-studio", "/extensions", "/game-creator",
                          "/advanced-bidding", "/vendor-network", "/business-operations",
                          "/email", "/products", "/funding", "/emergency-call"):
            with self.subTest(workspace=workspace):
                self.assertTrue(any(href.startswith(workspace) for href in hrefs))

    def test_restricted_business_development_route_fails_closed(self):
        response = self.page.goto(BASE_URL + "/business-development", wait_until="domcontentloaded")
        self.assertEqual(response.status, 503)
        self.assertIn("dedicated Tier 2 authentication", self.page.locator("body").inner_text())

    def test_public_pages_load_without_server_errors(self):
        paths = [
            "/", "/products", "/business-operations", "/member", "/game-creator",
            "/advanced-bidding", "/privacy", "/terms", "/greenmail", "/programs", "/creator-studio", "/extensions",
            "/vendor-network", "/email", "/funding", "/emergency-call", "/report",
            "/concierge-widget", "/concierge-avatar", "/participation", "/admin",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.page.goto(BASE_URL + path, wait_until="domcontentloaded")
                self.assertIsNotNone(response)
                self.assertEqual(response.status, 200, f"{path} returned {response.status}")
                self.assertTrue(self.page.locator("body").inner_text().strip())

    def test_owner_only_pages_remain_protected_without_a_session(self):
        for path in ("/ip-clearance", "/admin/complaints"):
            with self.subTest(path=path):
                response = self.page.request.get(BASE_URL + path)
                self.assertEqual(response.status, 401)

    def test_extension_manager_adapts_to_low_memory_phone_and_saves_local_notes(self):
        self.page.set_viewport_size({"width": 320, "height": 568})
        self.page.add_init_script("""
            Object.defineProperty(navigator, "deviceMemory", { configurable: true, get: () => 1 });
            Object.defineProperty(navigator, "hardwareConcurrency", { configurable: true, get: () => 2 });
        """)
        response = self.page.goto(BASE_URL + "/extensions", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.assertTrue(self.page.get_by_role("heading", name="Give each device the tools it can comfortably handle.").is_visible())
        self.assertIn("Lightweight", self.page.locator("#tier").inner_text())
        self.assertTrue(self.page.locator("#notes-tool").is_visible())
        self.assertFalse(self.page.locator("#image-tool").is_visible())
        dimensions = self.page.evaluate(
            "() => ({client: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth})"
        )
        self.assertLessEqual(dimensions["scroll"], dimensions["client"] + 2)
        self.page.locator("#notes").fill("Local device note")
        self.page.get_by_role("button", name="Save on this device").click()
        self.assertEqual(
            self.page.evaluate("localStorage.getItem('greenco.local.notes.v1')"),
            "Local device note",
        )

    def test_extension_manager_unlocks_local_modules_for_high_memory_device(self):
        self.page.add_init_script("""
            Object.defineProperty(navigator, "deviceMemory", { configurable: true, get: () => 8 });
            Object.defineProperty(navigator, "hardwareConcurrency", { configurable: true, get: () => 8 });
        """)
        response = self.page.goto(BASE_URL + "/extensions", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.assertIn("High capacity", self.page.locator("#tier").inner_text())
        self.assertTrue(self.page.locator("#image-tool").is_visible())
        self.assertTrue(self.page.locator("#batch-tool").is_visible())
        self.assertTrue(self.page.get_by_role("switch", name="Enable Batch Image Preview").is_enabled())

    def test_program_studio_requires_explicit_external_processing_consent(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        response = self.page.goto(BASE_URL + "/programs", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.assertTrue(self.page.get_by_role("heading", name="Generate a real source-code artifact.").is_visible())
        self.page.locator("#gc-artifact-title").fill("Public demo")
        self.page.locator("#gc-artifact-brief").fill("Create a small public demo utility.")
        requests = []
        self.page.on("request", lambda request: requests.append(request.url) if "/api/programs/generate" in request.url else None)
        self.page.get_by_role("button", name="Generate source file").click()
        self.assertIn(
            "Please approve external processing",
            self.page.locator("#gc-generation-status").inner_text(),
        )
        self.assertEqual(requests, [])
        self.assertTrue(self.page.locator("#gc-provider-consent").is_visible())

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

    def test_phone_viewports_have_no_horizontal_overflow(self):
        # Cover compact iPhone SE-sized screens through larger modern phones.
        for width, height in ((320, 568), (360, 800), (375, 667), (390, 844), (430, 932)):
            with self.subTest(width=width, height=height):
                self.page.set_viewport_size({"width": width, "height": height})
                response = self.page.goto(BASE_URL, wait_until="networkidle")
                self.assertEqual(response.status, 200)
                self.assertTrue(self.page.locator('meta[name="viewport"]').count())
                dimensions = self.page.evaluate(
                    "() => ({client: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth})"
                )
                self.assertLessEqual(
                    dimensions["scroll"], dimensions["client"] + 2,
                    f"Horizontal overflow at {width}x{height}: {dimensions}",
                )
                self.assertTrue(self.page.get_by_role("button", name="Ask GreenCo").is_visible())

    def test_concierge_widget_opens_and_fits_small_phone(self):
        self.page.set_viewport_size({"width": 320, "height": 568})
        self.page.goto(BASE_URL, wait_until="networkidle")
        self.page.get_by_role("button", name="Ask GreenCo").click()
        frame = self.page.frame_locator("#greenco-concierge-frame")
        self.assertTrue(frame.get_by_role("textbox", name="Your request").is_visible())
        self.assertTrue(frame.get_by_role("button", name="Send").is_visible())
        geometry = self.page.locator("#greenco-concierge-frame").evaluate(
            "(el) => { const r=el.getBoundingClientRect(); return {left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height}; }"
        )
        self.assertGreaterEqual(geometry["left"], -1)
        self.assertGreaterEqual(geometry["top"], -1)
        self.assertLessEqual(geometry["right"], 321)
        self.assertLessEqual(geometry["bottom"], 569)
        # Verify minimize before a navigation intent, because navigation intentionally
        # moves the parent page away from the iframe.
        frame.get_by_role("button", name="Minimize concierge").click()
        launcher = self.page.get_by_role("button", name="Ask GreenCo")
        launcher.wait_for(state="visible", timeout=3000)
        self.assertTrue(launcher.is_visible())
        self.page.get_by_role("button", name="Ask GreenCo").click()
        frame = self.page.frame_locator("#greenco-concierge-frame")
        frame.get_by_role("textbox", name="Your request").fill("Hello")
        frame.get_by_role("button", name="Send").click()
        # The widget submits asynchronously; wait for the assistant response rather
        # than sampling the message count immediately after the click.
        frame.locator(".msg").nth(2).wait_for(state="visible", timeout=5000)
        self.assertGreaterEqual(frame.locator(".msg").count(), 3)

    def test_initial_mobile_page_payload_is_bounded(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(BASE_URL, wait_until="networkidle")
        sizes = self.page.evaluate(
            """() => {
                const entries = performance.getEntriesByType("resource");
                const sameOrigin = entries.filter(e => new URL(e.name).origin === location.origin);
                return {
                    total: sameOrigin.reduce((n, e) => n + (e.encodedBodySize || 0), 0),
                    largest: Math.max(0, ...sameOrigin.map(e => e.encodedBodySize || 0)),
                    resources: sameOrigin.length
                };
            }"""
        )
        # A lightweight phone shell should not download model weights or desktop bundles.
        self.assertLessEqual(sizes["total"], 1_500_000, f"Same-origin mobile payload too large: {sizes}")
        self.assertLessEqual(sizes["largest"], 500_000, f"Single mobile resource too large: {sizes}")

    def test_concierge_shows_recoverable_message_when_connection_drops(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(BASE_URL, wait_until="networkidle")
        self.page.get_by_role("button", name="Ask GreenCo").click()
        frame = self.page.frame_locator("#greenco-concierge-frame")
        frame.get_by_role("textbox", name="Your request").fill("Please help")
        self.page.context.set_offline(True)
        frame.get_by_role("button", name="Send").click()
        self.assertTrue(frame.get_by_text("Failed to fetch", exact=False).is_visible())
        self.page.context.set_offline(False)


if __name__ == "__main__":
    unittest.main()
