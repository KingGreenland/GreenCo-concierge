import json
import os
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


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

    def test_standalone_website_client_embeds_clone_widget_and_checks_messages(self):
        website_root = Path(__file__).resolve().parents[1] / "website"
        handler = partial(SimpleHTTPRequestHandler, directory=str(website_root))
        static_server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        import threading
        thread = threading.Thread(target=static_server.serve_forever, daemon=True)
        thread.start()
        clone_url = "https://greenco-concierge-evolution-test.onrender.com"
        self.page.route(
            clone_url + "/concierge-widget",
            lambda route: route.fulfill(
                status=200,
                content_type="text/html",
                body="<html><body><script>parent.postMessage({type:'greenco-concierge-minimize'}, '*');</script></body></html>",
            ),
        )
        try:
            response = self.page.goto(
                "http://127.0.0.1:%s/" % static_server.server_address[1],
                wait_until="networkidle",
            )
            self.assertEqual(response.status, 200)
            self.assertEqual(self.page.locator("#concierge").get_attribute("src"),
                             clone_url + "/concierge-widget")
            self.assertEqual(self.page.locator("#open-brain").get_attribute("href"), clone_url)
            expect(self.page.locator("#concierge")).to_have_class("minimized", timeout=5000)
            self.assertIn("Concierge minimized", self.page.locator("#connection").inner_text())
            self.assertNotIn("GREENCO_CLONE_INTERFACE_TOKEN",
                             (website_root / "config.js").read_text(encoding="utf-8"))
        finally:
            static_server.shutdown()
            static_server.server_close()
            thread.join(timeout=2)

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

    def test_public_pages_load_without_server_errors(self):
        paths = [
            "/", "/products", "/business-operations", "/member", "/game-creator",
            "/advanced-bidding", "/privacy", "/terms", "/greenmail", "/programs", "/creator-studio", "/extensions",
            "/vendor-network", "/email", "/funding", "/emergency-call", "/report",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.page.goto(BASE_URL + path, wait_until="domcontentloaded")
                self.assertIsNotNone(response)
                self.assertEqual(response.status, 200, f"{path} returned {response.status}")
                self.assertTrue(self.page.locator("body").inner_text().strip())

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


    def test_extension_manager_file_hash_button(self):
        response = self.page.goto(BASE_URL + "/extensions", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.page.locator("#hash-file").set_input_files({
            "name": "hello.txt", "mimeType": "text/plain", "buffer": b"hello"
        })
        self.page.get_by_role("button", name="Calculate SHA-256").click()
        expect(self.page.locator("#hash-output")).to_contain_text("SHA-256:", timeout=5000)
        self.assertIn(
            "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",
            self.page.locator("#hash-output").inner_text(),
        )

    def test_funding_filters_and_reference_fx_conversion(self):
        self.page.route(
            "**/api/finance/fx?*",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "amount": "100", "base": "USD", "quote": "EUR",
                    "rate": "0.92", "converted_amount": "92.00",
                    "rate_date": "2026-12-04", "source": "synthetic browser fixture",
                    "disclaimer": "Reference rate only. No funds move.",
                }),
            ),
        )
        response = self.page.goto(BASE_URL + "/funding", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        cards = self.page.locator("#market-grid [data-type]")
        self.page.locator('#market-filters button[data-filter="digital"]').click()
        visible_types = cards.evaluate_all(
            "(els) => els.filter(el => getComputedStyle(el).display !== 'none').map(el => el.dataset.type)"
        )
        self.assertTrue(visible_types)
        self.assertTrue(all(value == "digital" for value in visible_types))
        self.page.locator('#market-filters button[data-filter="all"]').click()
        self.assertEqual(len(cards.evaluate_all(
            "(els) => els.filter(el => getComputedStyle(el).display !== 'none')"
        )), cards.count())
        self.page.locator("#fx-amount").fill("100")
        self.page.locator("#fx-base").select_option("USD")
        self.page.locator("#fx-quote").select_option("EUR")
        self.page.locator("#fx-convert").click()
        expect(self.page.locator("#fx-result")).to_contain_text("92.00", timeout=5000)
        self.assertIn("EUR", self.page.locator("#fx-result").inner_text())
        self.assertIn("No funds move", self.page.locator("#fx-meta").inner_text())

    def test_advanced_bidding_form_creates_plan_without_awarding_contract(self):
        response = self.page.goto(BASE_URL + "/advanced-bidding", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.page.locator("#title").fill("Prototype component sourcing")
        self.page.locator("#description").fill(
            "Request comparable supplier proposals for a non-binding prototype component order."
        )
        self.page.locator("#method").select_option("request_for_quote")
        self.page.locator("#currency").fill("USD")
        self.page.get_by_role("button", name="Create bidding plan").click()
        expect(self.page.locator("#result")).to_contain_text("planning_only", timeout=5000)
        result = self.page.locator("#result").inner_text()
        self.assertIn('"live_bid_collection": false', result)
        self.assertIn('"automated_award": false', result)
        self.assertIn('"payment_or_escrow": false', result)

    def test_program_studio_async_sandbox_run_can_be_cancelled_in_browser(self):
        run_id = "22222222-2222-4222-8222-222222222222"
        self.page.route(
            "**/api/programs/generate",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "artifact": {
                        "artifact_id": "11111111-1111-4111-8111-111111111111",
                        "title": "Synthetic cancellation test",
                        "language": "python",
                        "filename": "main.py",
                        "expires_at": "2026-12-05T00:00:00Z",
                        "sha256": "a" * 64,
                        "download_url": "/api/programs/artifacts/11111111-1111-4111-8111-111111111111/download",
                    }
                }),
            ),
        )
        self.page.route(
            "**/api/programs/artifacts/test",
            lambda route: route.fulfill(
                status=202,
                content_type="application/json",
                body=json.dumps({
                    "run_id": run_id, "status": "requested",
                    "status_url": "/api/programs/sandbox-runs/" + run_id,
                    "cancel_url": "/api/programs/sandbox-runs/" + run_id + "/cancel",
                }),
            ),
        )
        status_calls = {"count": 0}
        cancel_calls = {"count": 0}

        def status_response(route):
            status_calls["count"] += 1
            state = "cancelled" if cancel_calls["count"] else "running"
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "run": {
                        "run_id": run_id, "status": state, "sandbox_id": "synthetic-sandbox",
                        "exit_code": None, "output_text": "", "error_message": "",
                    }
                }),
            )

        self.page.route("**/api/programs/sandbox-runs/*", status_response)
        def cancel_response(route):
            cancel_calls["count"] += 1
            route.fulfill(
                status=202,
                content_type="application/json",
                body=json.dumps({"cancellation_requested": True}),
            )

        self.page.route("**/api/programs/sandbox-runs/*/cancel", cancel_response)
        response = self.page.goto(BASE_URL + "/programs", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.page.locator("#gc-artifact-title").fill("Synthetic cancellation test")
        self.page.locator("#gc-artifact-brief").fill("Create a harmless Python greeting utility.")
        self.page.locator("#gc-provider-consent").check()
        self.page.locator("#gc-generate-source").click()
        self.page.locator("#gc-artifact-result").wait_for(state="visible")
        self.page.locator("#gc-sandbox-consent").check()
        self.page.locator("#gc-test-source").click()
        self.page.locator("#gc-cancel-test").wait_for(state="visible")
        self.page.locator("#gc-cancel-test").click()
        expect(self.page.locator("#gc-sandbox-output")).to_contain_text("Test status: cancelled", timeout=5000)
        self.assertGreaterEqual(status_calls["count"], 2)
        self.assertEqual(cancel_calls["count"], 1)
        self.assertTrue(self.page.locator("#gc-cancel-test").is_hidden())
        self.assertTrue(self.page.locator("#gc-test-source").is_enabled())

    def test_mobile_viewport_has_no_horizontal_overflow(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(BASE_URL, wait_until="networkidle")
        dimensions = self.page.evaluate(
            "() => ({width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth})"
        )
        self.assertLessEqual(dimensions["scroll"], dimensions["width"] + 2)

    def test_member_concierge_chat_page_is_served_with_local_engine_status(self):
        response = self.page.goto(BASE_URL + "/concierge-chat", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        expect(self.page.locator("h1")).to_contain_text("Your GreenCo Concierge")
        self.assertTrue(self.page.locator("#public-data-consent").is_visible())
        self.assertFalse(self.page.locator("#provider-consent").count())
        self.assertFalse(self.page.locator("#cost-consent").count())
        self.assertTrue(self.page.locator("#task-form").is_visible())
        self.assertTrue(self.page.locator("#handoff-type").is_visible())
        self.assertTrue(self.page.locator("#handoff-send").is_visible())

    def test_member_concierge_handoff_calls_fix_coding_ai_route(self):
        captured = {}
        def handoff(route):
            captured["payload"] = route.request.post_data_json
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "handoff": "fix_coding_ai",
                "result": {"findings": [], "repair_needed": False},
                "source_written": False, "execution_enabled": False, "deployment_enabled": False,
            }))
        self.page.route("**/api/member/concierge/handoff", handoff)
        response = self.page.goto(BASE_URL + "/concierge-chat", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.page.locator("#handoff-type").select_option("code_review")
        self.page.locator("#handoff-language").select_option("python")
        self.page.locator("#handoff-content").fill("print('hello')\\n")
        self.page.locator("#handoff-send").click()
        expect(self.page.locator("#handoff-result")).to_contain_text("fix_coding_ai", timeout=5000)
        self.assertEqual(captured["payload"]["handoff_type"], "code_review")
        self.assertEqual(captured["payload"]["language"], "python")
        self.assertEqual(captured["payload"]["source"], "print('hello')\\n")

    def test_member_concierge_requires_public_data_confirmation_for_each_message(self):
        calls = {"count": 0}
        def chat(route):
            calls["count"] += 1
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "message": "Reply " + str(calls["count"]), "provider": "greenco_local",
                "external_model_calls": 0, "conversation_persisted": False,
            }))
        self.page.route("**/api/member/concierge/chat", chat)
        response = self.page.goto(BASE_URL + "/concierge-chat", wait_until="networkidle")
        self.assertEqual(response.status, 200)
        self.page.locator("#message").fill("First request")
        self.page.get_by_role("button", name="Send message").click()
        self.assertEqual(calls["count"], 0)
        self.page.locator("#public-data-consent").check()
        self.page.get_by_role("button", name="Send message").click()
        expect(self.page.locator("#messages")).to_contain_text("Reply 1", timeout=5000)
        self.assertEqual(calls["count"], 1)
        self.assertFalse(self.page.locator("#public-data-consent").is_checked())
        self.assertFalse(self.page.locator("#provider-consent").count())
        self.assertFalse(self.page.locator("#cost-consent").count())
        self.page.locator("#message").fill("Second request")
        self.page.get_by_role("button", name="Send message").click()
        self.assertEqual(calls["count"], 1)
        self.page.locator("#public-data-consent").check()
        self.page.get_by_role("button", name="Send message").click()
        self.assertEqual(calls["count"], 2)
        expect(self.page.locator("#messages")).to_contain_text("Reply 2", timeout=5000)
        self.assertFalse(self.page.locator("#public-data-consent").is_checked())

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

    def test_concierge_widget_sends_request_and_displays_local_response(self):
        captured = {}
        def command(route):
            captured["payload"] = route.request.post_data_json
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "status": "responded", "message": "Local Concierge routing responded.",
                "actions": [], "external_model_calls": 0,
            }))
        self.page.route("**/api/concierge/command", command)
        self.page.goto(BASE_URL, wait_until="networkidle")
        self.page.get_by_role("button", name="Ask GreenCo").click()
        frame = self.page.frame_locator("#greenco-concierge-frame")
        frame.get_by_role("textbox", name="Your request").fill("Help me find the right project area")
        frame.get_by_role("button", name="Send").click()
        expect(frame.locator("#messages")).to_contain_text("Local Concierge routing responded.", timeout=5000)
        self.assertEqual(captured["payload"]["message"], "Help me find the right project area")
        self.assertEqual(captured["payload"]["current_path"], "/")
        self.assertEqual(captured["payload"]["conversation"][0]["role"], "user")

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


    def test_concierge_widget_speech_controls_are_optional_and_typed_input_remains_available(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(BASE_URL, wait_until="networkidle")
        home_response = self.page.request.get(BASE_URL + "/")
        self.assertIn("microphone=(self)", home_response.headers.get("permissions-policy", ""))
        member_response = self.page.request.get(BASE_URL + "/member")
        self.assertIn("microphone=()", member_response.headers.get("permissions-policy", ""))
        widget_response = self.page.request.get(BASE_URL + "/concierge-widget")
        self.assertEqual(widget_response.status, 200)
        self.assertIn("microphone=(self)", widget_response.headers.get("permissions-policy", ""))
        self.page.get_by_role("button", name="Ask GreenCo").click()
        frame = self.page.frame_locator("#greenco-concierge-frame")
        expect(frame.locator("#mic")).to_be_visible()
        expect(frame.locator("#speak")).to_be_visible()
        expect(frame.locator("#stop-speech")).to_be_visible()
        textbox = frame.get_by_role("textbox", name="Your request")
        textbox.fill("A typed request remains available.")
        self.assertEqual(textbox.input_value(), "A typed request remains available.")
        speak = frame.locator("#speak")
        self.assertEqual(speak.get_attribute("aria-pressed"), "false")
        speak.click()
        self.assertEqual(speak.get_attribute("aria-pressed"), "true")
        speak.click()
        self.assertEqual(speak.get_attribute("aria-pressed"), "false")
        frame.locator("#stop-speech").click()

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
