"""Local-only browser smoke and authenticated acceptance tests.
The server uses an ephemeral PostgreSQL service and a disposable test account.
Outbound browser requests are blocked. No real payment, trading, email delivery,
external provider, or plant-control action is invoked.
"""
from __future__ import annotations
import json, os, socket, subprocess, sys, time, unittest
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["/", "/member", "/creator-studio", "/programs", "/game-creator",
"/advanced-bidding", "/vendor-network", "/business-operations", "/business-development",
"/concierge-avatar", "/email", "/emergency-call", "/concierge-widget", "/products",
"/funding", "/admin", "/report", "/admin/complaints", "/participation",
"/ip-clearance", "/privacy", "/terms"]
ALLOWED = {200, 401, 403, 503}

def reserve_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

class BrowserAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = reserve_port()
        cls.base = f"http://localhost:{cls.port}"
        env = os.environ.copy()
        Path("artifacts").mkdir(exist_ok=True)
        cls.server_log_path = Path("artifacts/browser-e2e-server.log")
        cls.server_log = cls.server_log_path.open("w+", encoding="utf-8")
        env.update({"PORT": str(cls.port), "PYTHONUNBUFFERED": "1", "GREENCO_DEBUG_ERRORS": "1",
            "DATABASE_URL": os.environ.get("DATABASE_URL", ""), "INTAKE_ENABLED": "false", "COMPLAINT_INTAKE_ENABLED": "false",
            "PARTICIPATION_INTAKE_ENABLED": "false", "AI_PROVIDER_ENABLED": "false",
            "PAYMENTS_ENABLED": "false", "TRADING_ENABLED": "false", "PLANT_CONTROL_ENABLED": "false"})
        cls.server = subprocess.Popen([sys.executable, "app.py"], cwd=ROOT, env=env,
                                      stdout=cls.server_log, stderr=subprocess.STDOUT)
        deadline = time.time() + 30
        while time.time() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError("Local test server exited during startup")
            try:
                with urlopen(cls.base + "/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError, OSError):
                time.sleep(.25)
        else:
            cls.server.terminate()
            raise RuntimeError("Local test server did not become healthy")
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)
        cls.report = {"environment":"local-isolated-test-server","outbound_network":"blocked",
            "forms_submitted":"disposable-test-only","external_actions":"not invoked","pages":[],"links":[],
            "controls":[],"javascript_errors":[]}

    @classmethod
    def tearDownClass(cls):
        try:
            cls.browser.close()
            cls.pw.stop()
            cls.server.terminate()
            try:
                cls.server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.server.kill()
            if getattr(cls, "server_log_handle", None):
                cls.server_log_handle.close()
            cls.server_log.flush()
            cls.server_log.close()
            if cls.server_log_path.exists():
                cls.report["server_log_tail"] = cls.server_log_path.read_text(
                    encoding="utf-8", errors="replace"
                )[-12000:]
        finally:
            Path("artifacts").mkdir(exist_ok=True)
            Path("artifacts/browser-e2e-report.json").write_text(
                json.dumps(cls.report, indent=2), encoding="utf-8")

    def new_page(self):
        context = self.browser.new_context(
            viewport={"width":1440,"height":1000}, service_workers="block")
        context.route("**/*", lambda route: route.continue_()
            if route.request.url.startswith(self.base + "/") else route.abort())
        page = context.new_page()
        page.on("pageerror", lambda error:
            self.report["javascript_errors"].append(str(error)))
        return context, page

    def test_primary_pages_render(self):
        context, page = self.new_page()
        try:
            for path in PAGES:
                response = page.goto(self.base + path, wait_until="domcontentloaded")
                self.assertIsNotNone(response, f"No response for {path}")
                self.assertIn(response.status, ALLOWED,
                    f"Unexpected HTTP {response.status} for {path}")
                self.assertNotEqual(response.status, 404, f"Missing route: {path}")
                self.assertTrue(page.locator("body").count())
                self.report["pages"].append(
                    {"path":path,"status":response.status,"title":page.title()})
        finally:
            context.close()

    def test_internal_links_do_not_return_404(self):
        context, page = self.new_page()
        try:
            for path in PAGES:
                response = page.goto(self.base + path, wait_until="domcontentloaded")
                if not response or response.status not in ALLOWED:
                    continue
                hrefs = page.locator("a[href]").evaluate_all(
                    "(nodes) => nodes.map(n => n.getAttribute('href')).filter(Boolean)")
                for href in hrefs:
                    if href.startswith(("#","mailto:","tel:","javascript:")):
                        continue
                    if href.startswith(("https://","http://")):
                        if not href.startswith(self.base + "/"):
                            self.report["links"].append(
                                {"from":path,"href":href,"result":"external-not-followed"})
                            continue
                        target = href
                    else:
                        target = self.base + "/" + href.lstrip("/")
                    result = context.request.get(target, timeout=10000)
                    self.report["links"].append(
                        {"from":path,"href":href,"status":result.status})
                    self.assertNotEqual(result.status, 404,
                        f"Broken link from {path}: {href}")
        finally:
            context.close()

    def test_responsive_layout_and_control_inventory(self):
        context, page = self.new_page()
        try:
            for path in ["/","/member","/creator-studio","/programs",
                         "/game-creator","/business-operations"]:
                for width in [390,768,1440]:
                    page.set_viewport_size({"width":width,"height":900})
                    response = page.goto(self.base + path, wait_until="domcontentloaded")
                    self.assertIsNotNone(response)
                    self.assertIn(response.status, ALLOWED)
                    data = page.evaluate("""() => ({
                      viewport:document.documentElement.clientWidth,
                      document:document.documentElement.scrollWidth,
                      buttons:[...document.querySelectorAll("button")].map(b=>({
                        text:(b.innerText||b.getAttribute("aria-label")||"").trim().slice(0,100),
                        disabled:b.disabled,type:b.type})),
                      forms:document.querySelectorAll("form").length,
                      inputs:document.querySelectorAll("input,select,textarea").length
                    })""")
                    self.report["controls"].append({"path":path,"width":width, **data})
                    self.assertGreater(data["viewport"], 0)
        finally:
            context.close()


    def test_member_signup_login_preferences_and_project_lifecycle(self):
        # This workflow runs only against the disposable PostgreSQL service in CI.
        import uuid
        context, page = self.new_page()
        email = f"browser-{uuid.uuid4().hex[:12]}@example.test"
        password = "Test-only-Password-842!"
        project_title = "Browser E2E disposable project"
        try:
            page.goto(self.base + "/member", wait_until="domcontentloaded")
            self.assertTrue(page.locator("#register a[href='/concierge-avatar']").count(), "Signup must offer optional character creation")
            page.locator("#register input[name='full_name']").fill("Browser Test Member")
            page.locator("#register input[name='email']").fill(email)
            page.locator("#register input[name='password']").fill(password)
            page.locator("#register button").click()
            page.locator("#auth").wait_for(state="hidden", timeout=15000)
            self.assertIn(email, page.locator("#identity").inner_text())

            page.locator("#project-title").fill(project_title)
            page.locator("#project-description").fill(
                "Disposable browser acceptance project. No external work is requested."
            )
            with page.expect_response(
                lambda response: response.url.endswith("/api/member/projects")
                and response.request.method == "POST"
            ) as project_response:
                page.locator("#project-create button[type='submit']").click()
            created = project_response.value
            self.assertEqual(
                created.status, 201,
                f"Project create API failed: HTTP {created.status} {created.text()}",
            )
            page.get_by_text(project_title, exact=True).wait_for(timeout=15000)

            enabled = page.locator(
                "#personalization-settings input[name='enabled']"
            )
            if enabled.is_checked():
                page.locator("#personalization-settings label.switch").first.click()
            self.assertFalse(enabled.is_checked(), "Preference switch did not toggle off")
            with page.expect_response(
                lambda response: response.url.endswith("/api/member/preferences")
                and response.request.method == "PUT"
            ) as preference_response:
                page.locator("#personalization-settings button").click()
            saved = preference_response.value
            server_log = self.server_log_path.read_text(encoding="utf-8")
            self.assertEqual(
                saved.status, 200,
                f"Preference save API failed: HTTP {saved.status} {saved.text()}\\n"
                f"Local server diagnostic: {server_log[-5000:]}",
            )
            self.assertIn(
                "Personalization settings saved.",
                page.locator("#status").inner_text(),
            )

            page.reload(wait_until="domcontentloaded")
            page.locator("#auth").wait_for(state="hidden", timeout=15000)
            self.assertFalse(page.locator(
                "#personalization-settings input[name='enabled']"
            ).is_checked())
            page.get_by_text(project_title, exact=True).wait_for(timeout=10000)

            page.locator("#logout").click()
            page.locator("#auth").wait_for(state="visible", timeout=10000)
            page.locator("#login input[name='email']").fill(email)
            page.locator("#login input[name='password']").fill(password)
            page.locator("#login button").click()
            page.locator("#auth").wait_for(state="hidden", timeout=15000)
            page.get_by_text(project_title, exact=True).wait_for(timeout=10000)

            # Delete the disposable account and its test records at the end.
            page.once("dialog", lambda dialog: dialog.accept(password))
            page.locator("#delete-account").click()
            page.locator("#auth").wait_for(state="visible", timeout=15000)
            self.report["authenticated_workflows"] = [{
                "flow":"signup-login-preferences-project-delete",
                "result":"passed",
                "test_account":"disposable-and-deleted",
            }]
        finally:
            context.close()

    def test_concierge_character_skin_creator_and_exports(self):
        import json
        context, page = self.new_page()
        context.set_default_timeout(10000)
        try:
            page.goto(self.base + "/", wait_until="domcontentloaded")
            self.assertTrue(page.locator("a[href='/concierge-avatar']").count(), "Homepage must expose Character Studio")
            page.goto(self.base + "/concierge-avatar", wait_until="domcontentloaded")
            page.locator("#skin-library").wait_for(state="visible")
            self.assertEqual(page.locator(".skin-pack").count(), 6)

            page.locator('[data-skin-pack="cosmic"]').click()
            self.assertEqual(page.locator("#custom-skin").input_value(), "#a98fd2")
            self.assertIn("theme-cosmos", page.locator(".avatar-stage").get_attribute("class"))
            self.assertIn("idle-float", page.locator("#avatar").get_attribute("class"))

            page.locator("#species").select_option("dragon")
            page.locator("#accessory").select_option("crown")
            page.locator("#animation-style").select_option("sway")
            page.locator("#animation-speed").fill("1.7")
            page.locator("#custom-skin").fill("#ab55cc")
            page.locator("#name").fill("Nova")
            self.assertIn("#ab55cc", page.locator("#avatar svg").inner_html())
            self.assertIn("idle-sway", page.locator("#avatar").get_attribute("class"))
            self.assertIn("accessory-layer", page.locator("#avatar svg").inner_html())

            with page.expect_download() as json_download:
                page.locator("#download").click()
            json_file = json_download.value
            payload = json.loads(Path(json_file.path()).read_text(encoding="utf-8"))
            self.assertEqual(payload["format"], "GreenCoConciergeCharacter")
            self.assertEqual(payload["character"]["species"], "dragon")
            self.assertEqual(payload["character"]["name"], "Nova")
            self.assertEqual(payload["character"]["accessory"], "crown")
            self.assertEqual(payload["character"]["customColors"]["skin"], "#ab55cc")

            with page.expect_download() as svg_download:
                page.locator("#download-svg").click()
            svg_file = svg_download.value
            svg_text = Path(svg_file.path()).read_text(encoding="utf-8")
            self.assertIn("<svg", svg_text)
            self.assertIn("@keyframes sway", svg_text)
            self.assertIn("accessory-layer", svg_text)

            # Round-trip the portable settings file through the import control.
            page.locator("#name").fill("Temporary")
            page.locator("#import-file").set_input_files({
                "name":"nova.greenco-character.json",
                "mimeType":"application/json",
                "buffer":json.dumps(payload).encode("utf-8"),
            })
            self.assertEqual(page.locator("#name").input_value(), "Nova")
            self.assertEqual(page.locator("#species").input_value(), "dragon")
            self.assertEqual(page.locator("#accessory").input_value(), "crown")
            self.report["character_creator"] = {
                "skin_packs":6,
                "custom_palette":"passed",
                "species_accessory_animation":"passed",
                "settings_download_import_roundtrip":"passed",
                "animated_svg_download":"passed",
            }
        finally:
            context.close()

    def test_no_uncaught_javascript_errors(self):
        context, page = self.new_page()
        try:
            for path in ["/","/member","/creator-studio","/programs",
                         "/game-creator","/business-operations","/email"]:
                page.goto(self.base + path, wait_until="domcontentloaded")
                page.wait_for_timeout(150)
            self.assertEqual(self.report["javascript_errors"], [],
                "Uncaught browser JavaScript errors detected")
        finally:
            context.close()

if __name__ == "__main__":
    unittest.main()
