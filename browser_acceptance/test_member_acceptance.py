"""Disposable PostgreSQL member acceptance tests.

Only synthetic accounts and data are created. The app runs locally, browser
requests to non-local origins are blocked, and no email/passkey/provider/payment
or production service is contacted.
"""
from __future__ import annotations

import base64
import os
import socket
import socketserver
import struct
import subprocess
import sys
import threading
import time
import unittest
import uuid
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from cryptography.fernet import Fernet

import member_accounts

ROOT = Path(__file__).resolve().parents[1]


class _ClamdFixtureHandler(socketserver.BaseRequestHandler):
    def _read_exact(self, size):
        chunks = bytearray()
        while len(chunks) < size:
            part = self.request.recv(size - len(chunks))
            if not part:
                raise ConnectionError("scanner client disconnected")
            chunks.extend(part)
        return bytes(chunks)

    def handle(self):
        try:
            prefix = self._read_exact(6)
            if prefix == b"zPING\x00":
                self.request.sendall(b"zPONG\x00")
                return
            protocol = prefix + self._read_exact(4)
            if protocol != b"zINSTREAM\x00":
                self.request.sendall(b"protocol error\n")
                return
            content = bytearray()
            while True:
                size = struct.unpack("!I", self._read_exact(4))[0]
                if size == 0:
                    break
                if len(content) + size > 10 * 1024 * 1024:
                    self.request.sendall(b"stream too large ERROR\n")
                    return
                content.extend(self._read_exact(size))
            if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in content:
                self.request.sendall(b"stream: Eicar-Test-Signature FOUND\n")
            else:
                self.request.sendall(b"stream: OK\n")
        except (ConnectionError, OSError, struct.error):
            return


class _ClamdFixtureServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def reserve_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class MemberAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("DATABASE_URL"):
            raise RuntimeError("A disposable PostgreSQL DATABASE_URL is required")
        cls.port = reserve_port()
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.clamd = _ClamdFixtureServer(("127.0.0.1", 0), _ClamdFixtureHandler)
        cls.clamd_thread = threading.Thread(target=cls.clamd.serve_forever, daemon=True)
        cls.clamd_thread.start()
        cls.artifact_key = Fernet.generate_key().decode("ascii")
        env = os.environ.copy()
        env.update({
            "CLAMD_HOST": "127.0.0.1",
            "CLAMD_PORT": str(cls.clamd.server_address[1]),
            "MEMBER_ARTIFACT_ENCRYPTION_KEY": cls.artifact_key,
            "PORT": str(cls.port),
            "HOST": "127.0.0.1",
            "PYTHONUNBUFFERED": "1",
            "INTAKE_ENABLED": "false",
            "COMPLAINT_INTAKE_ENABLED": "false",
            "PARTICIPATION_INTAKE_ENABLED": "false",
            "AI_PROVIDER_ENABLED": "false",
            "PAYMENTS_ENABLED": "false",
            "TRADING_ENABLED": "false",
            "PLANT_CONTROL_ENABLED": "false",
        })
        cls.log_path = Path("member-acceptance-server.log")
        cls.log = cls.log_path.open("w+", encoding="utf-8")
        cls.server = subprocess.Popen(
            [sys.executable, "app.py"], cwd=ROOT, env=env,
            stdout=cls.log, stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if cls.server.poll() is not None:
                cls.log.flush()
                raise RuntimeError("Local app exited during startup: " + cls.log_path.read_text(errors="replace")[-6000:])
            try:
                with urlopen(cls.base + "/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError, OSError):
                time.sleep(0.25)
        else:
            raise RuntimeError("Local app health endpoint did not become available")
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        browser = getattr(cls, "browser", None)
        if browser:
            browser.close()
        playwright = getattr(cls, "playwright", None)
        if playwright:
            playwright.stop()
        server = getattr(cls, "server", None)
        if server and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=8)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
        log = getattr(cls, "log", None)
        if log:
            log.flush()
            log.close()
        clamd = getattr(cls, "clamd", None)
        if clamd:
            clamd.shutdown()
            clamd.server_close()
        clamd_thread = getattr(cls, "clamd_thread", None)
        if clamd_thread:
            clamd_thread.join(timeout=3)

    def new_member_page(self):
        context = self.browser.new_context(viewport={"width": 390, "height": 844})
        context.route(
            "**/*",
            lambda route: route.continue_()
            if route.request.url.startswith(self.base + "/")
            else route.abort(),
        )
        page = context.new_page()
        page.goto(self.base + "/member", wait_until="domcontentloaded")
        return context, page

    def register(self, page, label):
        email = f"{label}-{uuid.uuid4().hex[:12]}@example.test"
        password = "Disposable-Test-Password-842!"
        page.locator("#register input[name='full_name']").fill("Synthetic " + label)
        page.locator("#register input[name='email']").fill(email)
        page.locator("#register input[name='password']").fill(password)
        with page.expect_response(
            lambda response: response.url.endswith("/api/member/register")
            and response.request.method == "POST"
        ) as registration:
            page.locator("#register button").click()
        response = registration.value
        self.assertEqual(response.status, 201, response.text() + "\nServer log:\n" + self.log_path.read_text(encoding="utf-8", errors="replace")[-8000:])
        page.locator("#workspace").wait_for(state="visible", timeout=15000)
        page.locator("#user-id").wait_for()
        return email, password

    def api_json(self, page, path, method="GET", payload=None):
        return page.evaluate(
            """async ({path, method, payload}) => {
              const response = await fetch(path, {
                method,
                credentials: "same-origin",
                headers: payload === null ? {} : {"Content-Type":"application/json"},
                body: payload === null ? undefined : JSON.stringify(payload)
              });
              return {status: response.status, body: await response.json()};
            }""",
            {"path": path, "method": method, "payload": payload},
        )

    def test_two_member_identity_preferences_login_and_deletion(self):
        context_a, page_a = self.new_member_page()
        context_b = page_b = None
        try:
            email_a, password_a = self.register(page_a, "member-a")
            identity_a = self.api_json(page_a, "/api/member/identity")
            self.assertEqual(identity_a["status"], 200)
            user_a = identity_a["body"]["identity"]["user_id"]
            concierge_a = identity_a["body"]["identity"]["concierge_id"]
            self.assertTrue(user_a)
            self.assertTrue(concierge_a)
            self.assertFalse(identity_a["body"]["identity"]["biometric_data_stored_by_greenco"])

            save = self.api_json(
                page_a, "/api/member/preferences", "PUT",
                {"preferences": {"personalization": {"enabled": False, "tone_enabled": False}}},
            )
            self.assertEqual(save["status"], 200, save["body"])
            self.assertFalse(save["body"]["preferences"]["personalization"]["enabled"])
            malformed_preference = self.api_json(
                page_a, "/api/member/preferences", "PUT",
                {"preferences": {"conversation": {"tone": ["warm"]}}},
            )
            self.assertEqual(malformed_preference["status"], 400, malformed_preference["body"])
            unchanged_profile = self.api_json(page_a, "/api/member/me")
            self.assertEqual(
                unchanged_profile["body"]["member"]["preferences"]["personalization"]["enabled"],
                False,
            )

            context_b, page_b = self.new_member_page()
            email_b, password_b = self.register(page_b, "member-b")
            identity_b = self.api_json(page_b, "/api/member/identity")
            self.assertEqual(identity_b["status"], 200)
            user_b = identity_b["body"]["identity"]["user_id"]
            concierge_b = identity_b["body"]["identity"]["concierge_id"]
            self.assertNotEqual(user_a, user_b)
            self.assertNotEqual(concierge_a, concierge_b)

            # Save a conflicting preference on member B and prove both profiles
            # remain isolated when either account is updated.
            save_b = self.api_json(
                page_b, "/api/member/preferences", "PUT",
                {"preferences": {"personalization": {"enabled": True, "tone_enabled": True},
                                 "conversation": {"tone": "professional"}}},
            )
            self.assertEqual(save_b["status"], 200, save_b["body"])
            profile_b = self.api_json(page_b, "/api/member/me")
            self.assertEqual(profile_b["status"], 200)
            self.assertEqual(profile_b["body"]["member"]["email"], email_b)
            prefs_b = profile_b["body"]["member"].get("preferences") or {}
            self.assertTrue(prefs_b["personalization"]["enabled"])
            self.assertEqual(prefs_b["conversation"]["tone"], "professional")

            # Member A can save emergency details only with explicit consent.
            synthetic_emergency = {
                "full_name": "Synthetic Member A",
                "callback_number": "+1 555 010 0101",
                "street_address": "100 Test Avenue",
                "unit": "Unit 2",
            }
            denied_emergency = self.api_json(
                page_a, "/api/member/emergency-profile", "PUT",
                {"profile": synthetic_emergency, "consented": False},
            )
            self.assertEqual(denied_emergency["status"], 403, denied_emergency["body"])
            saved_emergency = self.api_json(
                page_a, "/api/member/emergency-profile", "PUT",
                {"profile": synthetic_emergency, "consented": True},
            )
            self.assertEqual(saved_emergency["status"], 200, saved_emergency["body"])

            # The first browser context must continue to resolve only member A.
            profile_a = self.api_json(page_a, "/api/member/me")
            self.assertEqual(profile_a["status"], 200)
            self.assertEqual(profile_a["body"]["member"]["email"], email_a)
            self.assertFalse(
                profile_a["body"]["member"]["preferences"]["personalization"]["enabled"]
            )
            self.assertEqual(
                profile_a["body"]["emergency_profile"]["street_address"],
                "100 Test Avenue",
            )
            self.assertEqual(
                profile_b["body"].get("emergency_profile"),
                None,
            )
            self.assertEqual(
                self.api_json(page_b, "/api/member/me")["body"].get("emergency_profile"),
                None,
            )

            # Member A can revoke and erase its emergency profile.
            deleted_emergency = self.api_json(
                page_a, "/api/member/emergency-profile", "DELETE", {},
            )
            self.assertEqual(deleted_emergency["status"], 200, deleted_emergency["body"])
            self.assertEqual(
                self.api_json(page_a, "/api/member/me")["body"].get("emergency_profile"),
                None,
            )

            # Sign-out invalidates the server-side session; fresh sign-in restores it.
            logout = self.api_json(page_a, "/api/member/logout", "POST", {})
            self.assertEqual(logout["status"], 200)
            self.assertEqual(self.api_json(page_a, "/api/member/me")["status"], 401)
            page_a.reload(wait_until="domcontentloaded")
            page_a.locator("#auth").wait_for(state="visible", timeout=10000)
            page_a.locator("#login input[name='email']").fill(email_a)
            page_a.locator("#login input[name='password']").fill(password_a)
            with page_a.expect_response(
                lambda response: response.url.endswith("/api/member/login")
                and response.request.method == "POST"
            ) as login:
                page_a.locator("#login button").click()
            self.assertEqual(login.value.status, 200, login.value.text())
            page_a.locator("#workspace").wait_for(state="visible", timeout=10000)
            self.assertEqual(self.api_json(page_a, "/api/member/me")["status"], 200)

            # Verify backup-code generation, one-time consumption and session revocation.
            generated = self.api_json(
                page_a, "/api/member/recovery-codes", "POST",
                {"current_password": password_a},
            )
            self.assertEqual(generated["status"], 200, generated["body"])
            recovery_codes = generated["body"].get("recovery_codes") or []
            self.assertEqual(len(recovery_codes), 10)
            recovered_password = "Recovered-Test-Password-842!"
            recovered = self.api_json(
                page_a, "/api/member/password/recover", "POST",
                {"email": email_a, "recovery_code": recovery_codes[0], "password": recovered_password},
            )
            self.assertEqual(recovered["status"], 200, recovered["body"])
            self.assertEqual(self.api_json(page_a, "/api/member/me")["status"], 401)
            reused = self.api_json(
                page_a, "/api/member/password/recover", "POST",
                {"email": email_a, "recovery_code": recovery_codes[0],
                 "password": "Another-Recovery-Password-842!"},
            )
            # A consumed recovery code is rejected as invalid. Rate limiting is
            # a separate control and is not required for one-time-code replay safety.
            self.assertEqual(reused["status"], 400, reused["body"])
            self.assertFalse(member_accounts.recover_password_with_code(
                email_a, recovery_codes[0], "Another-Recovery-Password-842!"
            ))

            page_a.reload(wait_until="domcontentloaded")
            page_a.locator("#auth").wait_for(state="visible", timeout=10000)
            page_a.locator("#login input[name='email']").fill(email_a)
            page_a.locator("#login input[name='password']").fill(recovered_password)
            with page_a.expect_response(
                lambda response: response.url.endswith("/api/member/login")
                and response.request.method == "POST"
            ) as recovered_login:
                page_a.locator("#login button").click()
            self.assertEqual(recovered_login.value.status, 200, recovered_login.value.text())
            self.assertEqual(self.api_json(page_a, "/api/member/me")["status"], 200)
            password_a = recovered_password

            # Delete both synthetic accounts using their authenticated sessions.
            for page, password in ((page_a, password_a), (page_b, password_b)):
                deleted = self.api_json(
                    page, "/api/member/account", "DELETE", {"password": password}
                )
                self.assertEqual(deleted["status"], 200, deleted["body"])
                self.assertEqual(self.api_json(page, "/api/member/me")["status"], 401)
        finally:
            for context in (context_a, context_b):
                if context:
                    context.close()


    def test_member_artifact_api_versions_download_isolation_and_deletion(self):
        context_a, page_a = self.new_member_page()
        context_b, page_b = self.new_member_page()
        try:
            self.assertEqual(self.api_json(page_a, "/api/member/artifacts")["status"], 401)
            self.register(page_a, "artifact-owner")
            self.register(page_b, "artifact-outsider")
            malformed = self.api_json(page_a, "/api/member/artifacts", "POST", {
                "filename": "malformed.txt", "media_type": "text/plain", "content_base64": "%%%not-base64%%%",
            })
            self.assertEqual(malformed["status"], 400, malformed["body"])
            opaque = self.api_json(page_a, "/api/member/artifacts", "POST", {
                "filename": "opaque.bin", "media_type": "application/octet-stream",
                "content_base64": base64.b64encode(b"opaque binary").decode("ascii"),
            })
            self.assertEqual(opaque["status"], 400, opaque["body"])
            self.assertEqual(self.api_json(page_a, "/api/member/artifacts")["body"]["artifacts"], [])
            first_bytes = b"synthetic member-owned file version one"
            second_bytes = b"synthetic member-owned file version two"
            first = self.api_json(page_a, "/api/member/artifacts", "POST", {
                "filename": "project-notes.txt",
                "media_type": "text/plain",
                "content_base64": base64.b64encode(first_bytes).decode("ascii"),
            })
            self.assertEqual(first["status"], 201, first["body"])
            first_id = first["body"]["artifact"]["artifact_id"]
            self.assertEqual(first["body"]["artifact"]["version_number"], 1)
            second = self.api_json(page_a, "/api/member/artifacts", "POST", {
                "filename": "PROJECT-NOTES.txt",
                "media_type": "text/plain",
                "content_base64": base64.b64encode(second_bytes).decode("ascii"),
            })
            self.assertEqual(second["status"], 201, second["body"])
            second_id = second["body"]["artifact"]["artifact_id"]
            self.assertEqual(second["body"]["artifact"]["version_number"], 2)

            owner_list = self.api_json(page_a, "/api/member/artifacts")
            outsider_list = self.api_json(page_b, "/api/member/artifacts")
            self.assertEqual(owner_list["status"], 200)
            self.assertEqual(len(owner_list["body"]["artifacts"]), 2)
            self.assertEqual(outsider_list["status"], 200)
            self.assertEqual(outsider_list["body"]["artifacts"], [])

            download = self.api_json(page_a, "/api/member/artifacts/" + first_id)
            self.assertEqual(download["status"], 200, download["body"])
            self.assertEqual(base64.b64decode(download["body"]["content_base64"]), first_bytes)
            self.assertEqual(
                self.api_json(page_b, "/api/member/artifacts/" + first_id)["status"], 404
            )
            self.assertEqual(
                self.api_json(page_b, "/api/member/artifacts/" + first_id, "DELETE")["status"], 404
            )
            deleted = self.api_json(page_a, "/api/member/artifacts/" + first_id, "DELETE")
            self.assertEqual(deleted["status"], 200, deleted["body"])
            self.assertEqual(self.api_json(page_a, "/api/member/artifacts/" + first_id)["status"], 404)
            remaining = self.api_json(page_a, "/api/member/artifacts/" + second_id)
            self.assertEqual(remaining["status"], 200)
            self.assertEqual(base64.b64decode(remaining["body"]["content_base64"]), second_bytes)

            eicar = b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE"
            rejected = self.api_json(page_a, "/api/member/artifacts", "POST", {
                "filename": "infected.txt",
                "media_type": "text/plain",
                "content_base64": base64.b64encode(eicar).decode("ascii"),
            })
            self.assertEqual(rejected["status"], 400, rejected["body"])
            self.assertEqual(len(self.api_json(page_a, "/api/member/artifacts")["body"]["artifacts"]), 1)
        finally:
            context_a.close()
            context_b.close()

    def test_member_artifact_upload_download_delete_controls(self):
        context, page = self.new_member_page()
        try:
            self.register(page, "artifact-ui")
            page.locator("#member-artifact-file").set_input_files({
                "name": "browser-ui-notes.txt",
                "mimeType": "text/plain",
                "buffer": b"synthetic file uploaded through the member page",
            })
            with page.expect_response(
                lambda response: response.url.endswith("/api/member/artifacts")
                and response.request.method == "POST"
            ) as upload_response:
                page.locator("#artifact-upload-form button[type=submit]").click()
            self.assertEqual(upload_response.value.status, 201)
            page.locator("#member-artifact-list").get_by_text("browser-ui-notes.txt").wait_for()
            with page.expect_download() as download_info:
                page.get_by_role("button", name="Download").click()
            self.assertEqual(download_info.value.suggested_filename, "browser-ui-notes.txt")
            page.on("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="Delete version").click()
            page.get_by_text("No files saved yet. Choose a supported file above.").wait_for()
        finally:
            context.close()

    def test_greenmail_draft_and_send_gate_controls(self):
        context, page = self.new_member_page()
        try:
            page.goto(self.base + "/email", wait_until="domcontentloaded")
            page.locator("#greenmail-user").fill("synthetic.member")
            self.assertIn("synthetic.member@greenmail.com", page.locator("#greenmail-preview").inner_text())
            page.locator("#to").fill("client@example.com")
            page.locator("#subject").fill("Acceptance test message")
            page.locator("#body").fill("A synthetic email draft.")
            page.locator("#formal").click()
            self.assertIn("Dear [Recipient Name]", page.locator("#body").input_value())
            status = page.request.get(self.base + "/api/email/status").json()
            self.assertFalse(status["providers"]["greenmail_mailbox_provisioning_active"])
            self.assertFalse(status["providers"]["greenmail_inbound_mail_active"])
            self.assertTrue(page.locator("#send").is_disabled())
        finally:
            context.close()

    def test_emergency_call_page_keeps_location_local_and_does_not_place_call(self):
        context, page = self.new_member_page()
        try:
            self.register(page, "emergency-profile")
            saved = self.api_json(page, "/api/member/emergency-profile", "PUT", {
                "profile": {
                    "full_name": "Synthetic Emergency Member",
                    "street_address": "10 Test Avenue",
                    "callback_number": "+1 555 010 0101",
                },
                "consented": True,
            })
            self.assertEqual(saved["status"], 200, saved["body"])
            context.grant_permissions(["geolocation"], origin=self.base)
            context.set_geolocation({"latitude": 40.5, "longitude": -78.4, "accuracy": 15})
            post_requests = []
            page.on("request", lambda request: post_requests.append(request.url)
                    if request.method == "POST" else None)
            page.goto(self.base + "/emergency-call", wait_until="domcontentloaded")
            page.locator("#profile-notice").get_by_text("Your own saved emergency profile was loaded").wait_for()
            self.assertEqual(page.locator('a.call').get_attribute("href"), "tel:911")
            self.assertEqual(page.locator("#person").input_value(), "Synthetic Emergency Member")
            page.locator("#locate").click()
            # Avoid Playwright's eval-based wait_for_function: the app's CSP
            # intentionally disallows unsafe-eval. Poll the field through the
            # browser protocol until the geolocation callback populates it.
            location_deadline = time.monotonic() + 5
            while not page.locator("#coords").input_value() and time.monotonic() < location_deadline:
                page.wait_for_timeout(50)
            self.assertTrue(page.locator("#coords").input_value(), "Geolocation did not populate the local coordinates field")
            page.locator("#prepare").click()
            statement = page.locator("#statement").input_value()
            self.assertIn("40.500000, -78.400000", statement)
            self.assertFalse(post_requests)
            self.assertIn("GreenCo has not placed a call", page.locator("body").inner_text())
        finally:
            context.close()

    def test_business_projects_and_company_matrix_are_tenant_isolated(self):
        context_a, page_a = self.new_member_page()
        context_b, page_b = self.new_member_page()
        try:
            self.register(page_a, "business-owner")
            page_a.goto(self.base + "/business-operations", wait_until="domcontentloaded")
            page_a.locator("#business-project-form").wait_for(state="visible")
            page_a.locator("#bo-business").fill("Synthetic Works")
            page_a.locator("#bo-title").fill("Inventory planning workspace")
            page_a.locator("#bo-description").fill("Create a private inventory and workflow planning workspace for synthetic test operations.")
            page_a.locator("#bo-objectives").fill("Track stock levels and review reorder proposals.")
            page_a.locator("#bo-submit").click()
            page_a.locator("#business-project-list").get_by_text("Inventory planning workspace").wait_for()
            projects_a = self.api_json(page_a, "/api/business/projects")
            self.assertEqual(projects_a["status"], 200)
            self.assertEqual(len(projects_a["body"]["projects"]), 1)

            page_a.locator("#bm-create-form").wait_for(state="visible")
            page_a.locator("#bm-business-name").fill("Synthetic Works Matrix")
            page_a.locator("#bm-concierge-name").fill("Synthetic Operations Concierge")
            page_a.locator("#bm-create-form button[type=submit]").click()
            page_a.locator("#bm-list").get_by_text("Synthetic Works Matrix").wait_for()
            matrices_a = self.api_json(page_a, "/api/business-matrices")
            self.assertEqual(matrices_a["status"], 200)
            self.assertEqual(len(matrices_a["body"]["business_matrices"]), 1)
            matrix_id = matrices_a["body"]["business_matrices"][0]["company_id"]
            self.assertFalse(matrices_a["body"]["business_matrices"][0]["plant_automation_enabled"])

            self.register(page_b, "business-outsider")
            page_b.goto(self.base + "/business-operations", wait_until="domcontentloaded")
            projects_b = self.api_json(page_b, "/api/business/projects")
            matrices_b = self.api_json(page_b, "/api/business-matrices")
            self.assertEqual(projects_b["status"], 200)
            self.assertEqual(projects_b["body"]["projects"], [])
            self.assertEqual(matrices_b["status"], 200)
            self.assertEqual(matrices_b["body"]["business_matrices"], [])
            self.assertEqual(
                self.api_json(page_b, "/api/business-matrices/" + matrix_id)["status"], 404
            )

            updated = self.api_json(page_a, "/api/business-matrices/" + matrix_id, "PATCH", {
                "plant_automation_enabled": True,
            })
            self.assertEqual(updated["status"], 200, updated["body"])
            self.assertTrue(updated["body"]["business_matrix"]["plant_automation_enabled"])
            self.assertTrue(updated["body"]["business_matrix"]["human_acceptance_required"])
            self.assertFalse(updated["body"]["business_matrix"]["automatic_material_purchase"])
            self.assertFalse(updated["body"]["business_matrix"]["machine_dispatch_enabled"])
        finally:
            context_a.close()
            context_b.close()

    def test_game_creator_multiplatform_estimate_and_html5_download(self):
        context, page = self.new_member_page()
        try:
            page.goto(self.base + "/game-creator", wait_until="domcontentloaded")
            page.locator("#concept").fill("A cooperative moon base survival game with modular habitats and resource collection.")
            page.locator('input[name="platform"][value="windows_pc_steam"]').check()
            with page.expect_response(
                lambda response: response.url.endswith("/api/games/plan")
                and response.request.method == "POST"
            ) as response_info:
                page.locator("#game-form button[type=submit]").click()
            self.assertEqual(response_info.value.status, 200)
            result = response_info.value.json()
            self.assertEqual(result["market_quote"]["platform_porting_budget"]["selected_platform_count"], 2)
            self.assertFalse(result["market_quote"]["commercial_policy"]["automatic_charge"])
            self.assertIsNotNone(result["starter_project"])
            page.locator("#estimate").get_by_text("Indicative market budget").wait_for()
            with page.expect_download() as download_info:
                page.locator("#download").click()
            self.assertEqual(download_info.value.suggested_filename, "greenco-game-prototype.html")
        finally:
            context.close()

    def test_creator_studio_plan_and_parametric_export_controls(self):
        context, page = self.new_member_page()
        try:
            self.assertEqual(
                self.api_json(page, "/api/creator/plan", "POST", {
                    "mode": "from_scratch", "title": "Unauthorized", "description": "Create a workflow."
                })["status"],
                401,
            )
            self.register(page, "creator-member")
            page.goto(self.base + "/creator-studio", wait_until="domcontentloaded")
            page.locator("#title").fill("Acceptance Test Enclosure")
            page.locator("#description").fill("Create a rectangular enclosure starter model for a synthetic test.")
            page.locator("#mode").select_option("from_scratch")
            with page.expect_response(
                lambda response: response.url.endswith("/api/creator/plan")
                and response.request.method == "POST"
            ) as plan_response:
                page.locator("#creator-form button[type=submit]").click()
            self.assertEqual(plan_response.value.status, 200)
            page.locator("#plan-output").get_by_text("requirements_architect").wait_for()

            page.locator("#mode").select_option("technical_specs")
            page.locator("#length").fill("120")
            page.locator("#width").fill("80")
            page.locator("#height").fill("40")
            with page.expect_response(
                lambda response: response.url.endswith("/api/creator/model")
                and response.request.method == "POST"
            ) as model_response:
                page.locator("#model-button").click()
            self.assertEqual(model_response.value.status, 200)
            page.locator("#artifact-output").wait_for(state="visible")
            self.assertIn("cube([length, width, height]", page.locator("#artifact-output").inner_text())
            with page.expect_download() as download_info:
                page.locator("#download-button").click()
            self.assertEqual(download_info.value.suggested_filename, "Acceptance-Test-Enclosure.scad")
        finally:
            context.close()

    def test_member_project_crud_isolation_and_approval_lifecycle(self):
        context_a, page_a = self.new_member_page()
        context_b = page_b = context_anon = page_anon = None
        try:
            email_a, password_a = self.register(page_a, "project-owner")
            context_anon, page_anon = self.new_member_page()
            self.assertEqual(self.api_json(page_anon, "/api/member/projects")["status"], 401)
            context_b, page_b = self.new_member_page()
            email_b, password_b = self.register(page_b, "project-outsider")

            created = self.api_json(page_a, "/api/member/projects", "POST", {
                "title": "Synthetic project lifecycle",
                "description": "Exercise member-owned project CRUD and approval gates.",
                "category": "acceptance_test",
                "tags": ["synthetic", "isolated"],
            })
            self.assertEqual(created["status"], 201, created["body"])
            project_id = created["body"]["project"]["project_id"]

            owner_list = self.api_json(page_a, "/api/member/projects")
            outsider_list = self.api_json(page_b, "/api/member/projects")
            self.assertEqual(owner_list["status"], 200)
            self.assertEqual(len(owner_list["body"]["projects"]), 1)
            self.assertFalse(owner_list["body"]["capabilities"]["model_execution"])
            self.assertFalse(owner_list["body"]["capabilities"]["code_execution"])
            self.assertFalse(owner_list["body"]["capabilities"]["external_connectors"])
            self.assertFalse(owner_list["body"]["capabilities"]["payments"])
            self.assertFalse(owner_list["body"]["capabilities"]["deployment"])
            self.assertFalse(owner_list["body"]["capabilities"]["external_actions_enabled"])
            self.assertEqual(outsider_list["status"], 200)
            self.assertEqual(outsider_list["body"]["projects"], [])

            outsider_read = self.api_json(page_b, f"/api/member/projects/{project_id}")
            self.assertEqual(outsider_read["status"], 404)
            outsider_update = self.api_json(
                page_b, f"/api/member/projects/{project_id}", "PUT",
                {"title": "Unauthorized overwrite"},
            )
            self.assertEqual(outsider_update["status"], 404)
            outsider_delete = self.api_json(
                page_b, f"/api/member/projects/{project_id}", "DELETE"
            )
            self.assertEqual(outsider_delete["status"], 404)

            invalid = self.api_json(
                page_a, "/api/member/projects", "POST",
                {"title": "", "description": "Missing title should fail."},
            )
            self.assertEqual(invalid["status"], 400, invalid["body"])
            updated = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PATCH",
                {"title": "Revised synthetic project", "tags": ["revised"]},
            )
            self.assertEqual(updated["status"], 200, updated["body"])
            self.assertEqual(updated["body"]["project"]["description"],
                             "Exercise member-owned project CRUD and approval gates.")

            for status in ("requirements", "research", "scoped", "awaiting_approval"):
                moved = self.api_json(
                    page_a, f"/api/member/projects/{project_id}", "PUT", {"status": status}
                )
                self.assertEqual(moved["status"], 200, moved["body"])

            denied = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT", {"status": "approved"}
            )
            self.assertEqual(denied["status"], 403)
            approved = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT",
                {"status": "approved", "member_approved": True, "note": "Synthetic owner approval"},
            )
            self.assertEqual(approved["status"], 200, approved["body"])

            for status in ("building", "testing", "review"):
                moved = self.api_json(
                    page_a, f"/api/member/projects/{project_id}", "PUT", {"status": status}
                )
                self.assertEqual(moved["status"], 200, moved["body"])
            delivery_denied = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT", {"status": "delivered"}
            )
            self.assertEqual(delivery_denied["status"], 403)
            delivered = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT",
                {"status": "delivered", "member_approved": True, "note": "Synthetic delivery approval"},
            )
            self.assertEqual(delivered["status"], 200, delivered["body"])

            detail = self.api_json(page_a, f"/api/member/projects/{project_id}")
            self.assertEqual(detail["status"], 200)
            self.assertEqual(detail["body"]["project"]["status"], "delivered")
            self.assertGreaterEqual(len(detail["body"]["project"]["events"]), 10)

            deleted = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "DELETE"
            )
            self.assertEqual(deleted["status"], 200, deleted["body"])
            self.assertEqual(
                self.api_json(page_a, f"/api/member/projects/{project_id}")["status"], 404
            )

            for page, password in ((page_a, password_a), (page_b, password_b)):
                result = self.api_json(
                    page, "/api/member/account", "DELETE", {"password": password}
                )
                self.assertEqual(result["status"], 200, result["body"])
            self.assertEqual(self.api_json(page_a, "/api/member/me")["status"], 401)
            self.assertEqual(self.api_json(page_b, "/api/member/me")["status"], 401)
        finally:
            for context in (context_a, context_b):
                if context:
                    context.close()




    def test_member_project_workspace_ui_create_update_refresh(self):
        context, page = self.new_member_page()
        try:
            self.register(page, "project-ui-member")
            page.locator("#member-projects").wait_for(state="visible")
            empty_state = page.locator("#member-project-list").get_by_text("No project workspaces yet")
            empty_state.wait_for(state="visible", timeout=10000)
            form = page.locator("#project-create-form")
            form.locator('input[name="title"]').fill("Synthetic UI project")
            form.locator('textarea[name="description"]').fill("Created through the member workspace interface.")
            form.locator('input[name="category"]').fill("software")
            form.locator('input[name="tags"]').fill("ui, acceptance")
            with page.expect_response(
                lambda response: response.url.endswith("/api/member/projects")
                and response.request.method == "POST"
            ) as created:
                form.locator('button[type="submit"]').click()
            self.assertEqual(created.value.status, 201, created.value.text())
            card = page.locator("#member-project-list article").filter(has_text="Synthetic UI project")
            card.wait_for(state="visible")
            self.assertIn("Created through the member workspace interface.", card.inner_text())
            card.locator('input[aria-label="Project title"]').fill("Updated UI project")
            with page.expect_response(
                lambda response: "/api/member/projects/" in response.url
                and response.request.method == "PATCH"
            ) as updated:
                card.locator("button", has_text="Save project details").click()
            self.assertEqual(updated.value.status, 200, updated.value.text())
            page.locator("#member-project-list article").filter(has_text="Updated UI project").wait_for()
            with page.expect_response(
                lambda response: response.url.endswith("/api/member/projects")
                and response.request.method == "GET"
            ) as refreshed:
                page.locator("#refresh-projects").click()
            self.assertEqual(refreshed.value.status, 200)
            self.assertIn("Updated UI project", page.locator("#member-project-list").inner_text())

            card = page.locator("#member-project-list article").filter(has_text="Updated UI project")
            card.locator('select[aria-label="New project status"]').select_option("requirements")
            with page.expect_response(
                lambda response: "/api/member/projects/" in response.url
                and response.request.method == "PUT"
            ) as moved:
                card.locator("button", has_text="Update status").click()
            self.assertEqual(moved.value.status, 200, moved.value.text())
            page.locator("#member-project-list article").filter(
                has_text="Updated UI project · requirements"
            ).wait_for()

            card = page.locator("#member-project-list article").filter(has_text="Updated UI project")
            self.assertIn("Project activity", card.locator("details summary").inner_text())
            with page.expect_response(
                lambda response: "/api/member/projects/" in response.url
                and response.request.method == "GET"
            ) as activity:
                card.locator("details summary").click()
            self.assertEqual(activity.value.status, 200)
            card.get_by_text("project_created", exact=False).wait_for(state="visible", timeout=5000)
            self.assertIn("project_updated", card.inner_text())
            page.once("dialog", lambda dialog: dialog.accept())
            with page.expect_response(
                lambda response: "/api/member/projects/" in response.url
                and response.request.method == "DELETE"
            ) as deleted:
                card.locator("button", has_text="Delete project").click()
            self.assertEqual(deleted.value.status, 200, deleted.value.text())
            page.locator("#member-project-list").get_by_text("No project workspaces yet").wait_for()
            self.assertIn("No project workspaces yet", page.locator("#member-project-list").inner_text())
        finally:
            context.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
