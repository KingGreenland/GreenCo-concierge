"""Disposable PostgreSQL member acceptance tests.

Only synthetic accounts and data are created. The app runs locally, browser
requests to non-local origins are blocked, and no email/passkey/provider/payment
or production service is contacted.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import unittest
import uuid
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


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
        env = os.environ.copy()
        env.update({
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
        self.assertEqual(response.status, 201, response.text() + "\\nServer log:\\n" + self.log_path.read_text(encoding="utf-8", errors="replace")[-8000:])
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

            context_b, page_b = self.new_member_page()
            email_b, password_b = self.register(page_b, "member-b")
            identity_b = self.api_json(page_b, "/api/member/identity")
            self.assertEqual(identity_b["status"], 200)
            user_b = identity_b["body"]["identity"]["user_id"]
            concierge_b = identity_b["body"]["identity"]["concierge_id"]
            self.assertNotEqual(user_a, user_b)
            self.assertNotEqual(concierge_a, concierge_b)

            profile_b = self.api_json(page_b, "/api/member/me")
            self.assertEqual(profile_b["status"], 200)
            self.assertEqual(profile_b["body"]["member"]["email"], email_b)
            prefs_b = profile_b["body"]["member"].get("preferences") or {}
            self.assertNotEqual(prefs_b.get("personalization", {}).get("enabled"), False)

            # The first browser context must continue to resolve only member A.
            profile_a = self.api_json(page_a, "/api/member/me")
            self.assertEqual(profile_a["status"], 200)
            self.assertEqual(profile_a["body"]["member"]["email"], email_a)
            self.assertFalse(
                profile_a["body"]["member"]["preferences"]["personalization"]["enabled"]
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
            self.assertEqual(reused["status"], 400, reused["body"])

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


    def test_member_project_crud_isolation_and_approval_lifecycle(self):
        context_a, page_a = self.new_member_page()
        context_b = page_b = None
        try:
            email_a, password_a = self.register(page_a, "project-owner")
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

            updated = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT",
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



    def test_member_project_api_isolation_lifecycle_and_approval(self):
        context_a, page_a = self.new_member_page()
        context_b = page_b = context_anon = page_anon = None
        try:
            email_a, password_a = self.register(page_a, "project-owner-a")
            email_b, password_b = None, None

            # Unauthenticated project listing is never public.
            context_anon, page_anon = self.new_member_page()
            self.assertEqual(self.api_json(page_anon, "/api/member/projects")["status"], 401)

            context_b, page_b = self.new_member_page()
            email_b, password_b = self.register(page_b, "project-owner-b")

            created = self.api_json(
                page_a, "/api/member/projects", "POST",
                {
                    "title": "Synthetic inventory application",
                    "description": "Track stock, reorder points and reports.",
                    "category": "software",
                    "tags": ["inventory", "reporting"],
                },
            )
            self.assertEqual(created["status"], 201, created["body"])
            project_id = created["body"]["project"]["project_id"]
            self.assertEqual(created["body"]["project"]["status"], "draft")

            listing = self.api_json(page_a, "/api/member/projects")
            self.assertEqual(listing["status"], 200)
            self.assertEqual(len(listing["body"]["projects"]), 1)
            self.assertFalse(listing["body"]["capabilities"]["model_execution"])
            self.assertFalse(listing["body"]["capabilities"]["code_execution"])
            self.assertFalse(listing["body"]["capabilities"]["external_connectors"])
            self.assertFalse(listing["body"]["capabilities"]["payments"])
            self.assertFalse(listing["body"]["capabilities"]["deployment"])
            self.assertFalse(listing["body"]["capabilities"]["external_actions_enabled"])

            # Another member cannot enumerate, read, update or delete this project.
            self.assertEqual(self.api_json(page_b, "/api/member/projects")["body"]["projects"], [])
            foreign_read = self.api_json(page_b, f"/api/member/projects/{project_id}")
            self.assertEqual(foreign_read["status"], 404)
            foreign_update = self.api_json(
                page_b, f"/api/member/projects/{project_id}", "PATCH",
                {"title": "Unauthorized overwrite"},
            )
            self.assertEqual(foreign_update["status"], 404, foreign_update["body"])
            foreign_delete = self.api_json(
                page_b, f"/api/member/projects/{project_id}", "DELETE", {},
            )
            self.assertEqual(foreign_delete["status"], 404, foreign_delete["body"])

            # Owner can read and update; invalid input is rejected.
            detail = self.api_json(page_a, f"/api/member/projects/{project_id}")
            self.assertEqual(detail["status"], 200)
            self.assertEqual(detail["body"]["project"]["title"], "Synthetic inventory application")
            updated = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PATCH",
                {"title": "Revised inventory application", "tags": ["inventory", "verified"]},
            )
            self.assertEqual(updated["status"], 200, updated["body"])
            self.assertEqual(updated["body"]["project"]["title"], "Revised inventory application")
            invalid = self.api_json(
                page_a, "/api/member/projects", "POST",
                {"title": "", "description": "Missing title should fail."},
            )
            self.assertEqual(invalid["status"], 400, invalid["body"])

            # Lifecycle is advisory state only; approval milestones require explicit member approval.
            for status in ("requirements", "research", "scoped", "awaiting_approval"):
                transition = self.api_json(
                    page_a, f"/api/member/projects/{project_id}", "PUT", {"status": status},
                )
                self.assertEqual(transition["status"], 200, transition["body"])
            blocked_approval = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT", {"status": "approved"},
            )
            self.assertEqual(blocked_approval["status"], 403, blocked_approval["body"])
            approved = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT",
                {"status": "approved", "member_approved": True, "note": "Synthetic owner approval."},
            )
            self.assertEqual(approved["status"], 200, approved["body"])
            for status in ("building", "testing", "review"):
                transition = self.api_json(
                    page_a, f"/api/member/projects/{project_id}", "PUT", {"status": status},
                )
                self.assertEqual(transition["status"], 200, transition["body"])
            blocked_delivery = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT", {"status": "delivered"},
            )
            self.assertEqual(blocked_delivery["status"], 403, blocked_delivery["body"])
            delivered = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "PUT",
                {"status": "delivered", "member_approved": True, "note": "Synthetic owner accepted delivery."},
            )
            self.assertEqual(delivered["status"], 200, delivered["body"])

            final_detail = self.api_json(page_a, f"/api/member/projects/{project_id}")
            self.assertEqual(final_detail["status"], 200)
            self.assertEqual(final_detail["body"]["project"]["status"], "delivered")
            self.assertEqual(len(final_detail["body"]["project"]["events"]), 11)

            deleted = self.api_json(
                page_a, f"/api/member/projects/{project_id}", "DELETE", {},
            )
            self.assertEqual(deleted["status"], 200, deleted["body"])
            self.assertEqual(self.api_json(page_a, f"/api/member/projects/{project_id}")["status"], 404)
            self.assertEqual(self.api_json(page_b, "/api/member/projects")["body"]["projects"], [])

            for page, password in ((page_a, password_a), (page_b, password_b)):
                result = self.api_json(page, "/api/member/account", "DELETE", {"password": password})
                self.assertEqual(result["status"], 200, result["body"])
        finally:
            for context in (context_a, context_b, context_anon):
                if context:
                    context.close()


    def test_member_project_workspace_ui_create_update_refresh(self):
        context, page = self.new_member_page()
        try:
            self.register(page, "project-ui-member")
            page.locator("#member-projects").wait_for(state="visible")
            self.assertIn("No project workspaces yet", page.locator("#member-project-list").inner_text())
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
        finally:
            context.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
