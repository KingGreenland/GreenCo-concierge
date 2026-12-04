import json
import app
import http.client
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
from urllib.error import HTTPError
from unittest.mock import patch

from app import Handler, rate_limited


class ConciergeHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        # Most existing endpoint tests exercise the enabled path; feature-off
        # tests override this patch explicitly and verify server enforcement.
        self._default_feature_patch = patch("app.member_feature_enabled", return_value=True)
        self._default_feature_patch.start()
        self.addCleanup(self._default_feature_patch.stop)

    def get(self, path):
        with urlopen(self.base_url + path, timeout=3) as response:
            return response.status, response.headers, response.read()

    def test_business_operations_page_exposes_private_project_workspace(self):
        status, _, body = self.get("/business-operations")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="business-project-form"', page)
        self.assertIn("/api/business/projects", page)
        self.assertIn("Sign in", page)
        self.assertIn('id="bo-source-mode"', page)
        self.assertIn('value="image_reference"', page)
        self.assertIn('value="cad_design_adaptation"', page)
        self.assertIn('id="bo-outputs"', page)
        self.assertIn("image analysis not yet active", page)

    def test_member_portal_exposes_delivery_manifest_review_panel(self):
        status, _, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Delivery manifest and customer acceptance", page)
        self.assertIn("Customer acceptance only confirms receipt", page)

    def test_production_release_check_requires_owner_auth_and_fails_closed(self):
        path = "/api/admin/production-release-check/GC-IP-1"
        def get_any_response(target):
            try:
                return self.get(target)
            except HTTPError as exc:
                return exc.code, exc.headers, exc.read()
        with patch.object(Handler, "authorized", return_value=False):
            status, _, body = get_any_response(path)
            self.assertEqual(status, 401)
            self.assertIn(b"authentication required", body)

        blocked = {
            "allowed": False,
            "decision_status": "blocked",
            "reasons": ["Independent security/IP review is incomplete"],
        }
        with patch.object(Handler, "authorized", return_value=True), \
             patch("app.database.database_url", return_value="postgresql://test"), \
             patch("app.database.initialize"), \
             patch("app.database.production_release_decision", return_value=blocked):
            status, _, body = self.get(path)
        self.assertEqual(status, 200)
        result = json.loads(body)["production_release"]
        self.assertFalse(result["allowed"])
        self.assertEqual(result["decision_status"], "blocked")
        self.assertIn("Independent security/IP review is incomplete", result["reasons"])

    def test_production_release_check_fails_closed_without_database(self):
        path = "/api/admin/production-release-check/GC-IP-1"
        with patch.object(Handler, "authorized", return_value=True), \
             patch("app.database.database_url", return_value=""):
            try:
                status, _, body = self.get(path)
            except HTTPError as exc:
                status, body = exc.code, exc.read()
        self.assertEqual(status, 503)
        self.assertIn(b"IP clearance database is not configured", body)

    def test_member_feature_switches_block_each_protected_action(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        disabled = {
            "ai_assistance_enabled", "business_operations_enabled",
            "code_testing_enabled", "research_enabled",
            "file_uploads_enabled", "emergency_profile_enabled",
        }
        def feature_allowed(_member_id, feature):
            return feature not in disabled
        requests = [
            ("POST", "/api/member/ai/assist", {"project_id": project_id, "task": "Summarize"}, "AI Assistance"),
            ("POST", "/api/business/projects", {"business_name": "Example", "description": "A business project"}, "Business Operations"),
            ("POST", f"/api/member/projects/{project_id}/code-tests", {}, "Isolated Code Testing"),
            ("POST", f"/api/member/projects/{project_id}/research/search", {"query": "robotics"}, "Research Connectors"),
            ("POST", f"/api/member/projects/{project_id}/files", {}, "file uploads"),
            ("PUT", "/api/member/emergency-profile", {"profile": {}, "consented": True}, "Emergency Profile"),
        ]
        with patch.object(app.member_accounts, "initialize"), \
             patch.object(Handler, "member_id", return_value=member_id), \
             patch.object(Handler, "same_origin_request", return_value=True), \
             patch("app.member_feature_enabled", side_effect=feature_allowed), \
             patch("app.rate_limited", return_value=False):
            for method, path, payload_data, expected in requests:
                payload = json.dumps(payload_data).encode()
                connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
                connection.request(method, path, body=payload, headers={
                    "Content-Type": "application/json",
                    "Content-Length": str(len(payload)),
                    "Origin": self.base_url,
                })
                response = connection.getresponse()
                data = json.loads(response.read())
                self.assertEqual(response.status, 403, path)
                self.assertIn(expected, data["error"], path)
                connection.close()

        with patch.object(app.member_accounts, "initialize"), \
             patch.object(Handler, "member_id", return_value=member_id), \
             patch.object(Handler, "same_origin_request", return_value=True), \
             patch("app.member_feature_enabled", return_value=False), \
             patch("app.rate_limited", return_value=False):
            payload = json.dumps({"title": "Private", "description": "A private test project"}).encode()
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects", body=payload, headers={
                "Content-Type": "application/json",
                "Content-Length": str(len(payload)),
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("Project Workspace", data["error"])
            connection.close()

    def test_emergency_profile_is_hidden_when_member_switch_is_off(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        member = {"member_id": member_id, "full_name": "Test Member", "email": "member@example.test", "preferences": {}}
        with patch.object(app.member_accounts, "initialize"), \
             patch.object(Handler, "member_id", return_value=member_id), \
             patch.object(Handler, "same_origin_request", return_value=True), \
             patch.object(app.member_accounts, "get_member", return_value=member), \
             patch.object(app.member_accounts, "get_emergency_profile") as get_profile, \
             patch("app.member_feature_enabled", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/me", headers={"Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertIsNone(data["emergency_profile"])
            get_profile.assert_not_called()
            connection.close()

    def test_member_feature_preference_lookup_fails_closed(self):
        # Remove the default enabled-feature patch so the real fail-closed
        # preference resolver is exercised below.
        self._default_feature_patch.stop()
        with patch.object(app.member_accounts, "get_member", return_value={
            "preferences": {"features": {"project_workspace_enabled": True}}
        }):
            self.assertTrue(app.member_feature_enabled("11111111-1111-4111-8111-111111111111", "project_workspace_enabled"))
        with patch.object(app.member_accounts, "get_member", side_effect=RuntimeError("database unavailable")):
            self.assertFalse(app.member_feature_enabled("11111111-1111-4111-8111-111111111111", "project_workspace_enabled"))
        self.assertFalse(app.member_feature_enabled(None, "project_workspace_enabled"))

    def test_business_project_submission_requires_member_session(self):
        payload = json.dumps({"business_name": "Example", "description": "Build inventory software"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/business/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

    def test_business_project_submission_persists_for_authenticated_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project = {"project_id": "22222222-2222-4222-8222-222222222222", "status": "submitted", "title": "Inventory"}
        payload_data = {
            "business_name": "Example Manufacturing",
            "title": "Inventory",
            "description": "Track stock and reorder points",
            "objectives": "Reduce stockouts",
            "requested_capabilities": ["Inventory", "Reporting"],
        }
        payload = json.dumps(payload_data).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_operations, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_operations, "create_project", return_value=project) as create, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/business/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertTrue(data["created"])
            self.assertEqual(data["project"]["status"], "submitted")
            create.assert_called_once_with(member_id, payload_data)
            connection.close()

    def test_business_project_list_is_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        projects = [{"project_id": "22222222-2222-4222-8222-222222222222", "title": "Private"}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_operations, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_operations, "list_projects", return_value=projects) as listing, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/business/projects")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["projects"], projects)
            listing.assert_called_once_with(member_id)
            connection.close()

    def test_business_project_detail_only_returns_owner_scoped_records(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        project = {"project_id": project_id, "title": "Private", "status": "submitted"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_operations, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_operations, "get_project", return_value=project) as get_project, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/business/projects/" + project_id)
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["project"], project)
            get_project.assert_called_once_with(member_id, project_id)
            connection.close()

    def test_business_project_api_rejects_cross_origin_submission(self):
        payload = json.dumps({"business_name": "Example", "description": "Test"}).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/business/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": "https://attacker.example",
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("Cross-origin", data["error"])
            connection.close()

    def test_member_project_workspace_page_exposes_create_form(self):
        status, _, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="member-projects"', page)
        self.assertIn('id="project-create"', page)
        self.assertIn("/api/member/projects", page)
        self.assertIn("Your creation projects", page)

    def test_member_project_list_requires_authenticated_member(self):
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

    def test_member_project_list_is_scoped_to_authenticated_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        projects = [{"project_id": "22222222-2222-4222-8222-222222222222", "title": "Private"}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_projects, "list_projects", return_value=projects) as listing, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["projects"], projects)
            listing.assert_called_once_with(member_id)
            connection.close()

    def test_member_project_create_requires_authenticated_member_and_valid_origin(self):
        payload = json.dumps({"title": "My tool", "description": "Create a useful tool", "category": "software"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": "https://attacker.example",
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("Cross-origin", data["error"])
            connection.close()

    def test_member_project_create_persists_for_authenticated_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project = {"project_id": "22222222-2222-4222-8222-222222222222", "status": "draft", "title": "My tool"}
        payload_data = {"title": "My tool", "description": "Create a useful tool", "category": "software", "tags": ["automation"]}
        payload = json.dumps(payload_data).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_projects, "create_project", return_value=project) as create, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertEqual(data["project"], project)
            create.assert_called_once_with(member_id, payload_data)
            connection.close()

    def test_member_project_approval_route_requires_explicit_member_approval(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        payload = json.dumps({"status": "approved", "note": "Approve build"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_projects, "transition_project", side_effect=PermissionError("Explicit member approval is required")), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id, body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("approval", data["error"])
            connection.close()

    def test_member_workspace_page_exposes_private_file_intake(self):
        status, _, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('type="file"', page)
        self.assertIn("Upload selected file", page)
        self.assertIn("Quarantined", page)

    def test_project_capabilities_report_quarantined_file_intake(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("GET", "/api/member/projects/capabilities")
        response = connection.getresponse()
        data = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertIn("files", data)
        self.assertFalse(data["files"]["ai_access"])
        self.assertFalse(data["files"]["file_execution"])
        self.assertIn("scanner", data["files"])
        connection.close()

    def test_project_file_list_requires_authenticated_member(self):
        project_id = "22222222-2222-4222-8222-222222222222"
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/files")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

    def test_project_file_list_is_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        files = [{"file_id": "33333333-3333-4333-8333-333333333333", "original_filename": "brief.txt", "scan_status": "quarantined"}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_files, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_files, "list_files", return_value=files) as listing, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/files")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["files"], files)
            listing.assert_called_once_with(member_id, project_id)
            connection.close()

    def test_project_file_download_is_attachment_with_nosniff(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        file_id = "33333333-3333-4333-8333-333333333333"
        stored = {"original_filename": "brief.txt", "content_type": "text/plain", "content": b"private brief"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_files, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_files, "get_file", return_value=stored) as get_file, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/files/" + file_id)
            response = connection.getresponse()
            body = response.read()
            self.assertEqual(response.status, 200)
            self.assertEqual(body, b"private brief")
            self.assertIn("attachment", response.getheader("Content-Disposition"))
            self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
            get_file.assert_called_once_with(member_id, project_id, file_id)
            connection.close()

    def test_project_file_upload_uses_authenticated_member_and_validates_multipart(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        boundary = "greenco-route-test"
        body = (
            "--" + boundary + "\r\n"
            'Content-Disposition: form-data; name="file"; filename="brief.txt"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "private brief\r\n"
            "--" + boundary + "--\r\n"
        ).encode()
        stored = {"file_id": "33333333-3333-4333-8333-333333333333", "scan_status": "quarantined"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_files, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_files, "parse_multipart_file", return_value=("brief.txt", b"private brief", "text/plain")) as parse, patch.object(app.project_files, "store_file", return_value=stored) as store, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/files", body=body, headers={
                "Content-Type": "multipart/form-data; boundary=" + boundary,
                "Content-Length": str(len(body)), "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertEqual(data["file"], stored)
            parse.assert_called_once()
            store.assert_called_once_with(member_id, project_id, "brief.txt", b"private brief", "text/plain")
            connection.close()

    def test_project_file_delete_is_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        file_id = "33333333-3333-4333-8333-333333333333"
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_files, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_files, "delete_file", return_value=True) as delete, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/member/projects/" + project_id + "/files/" + file_id, headers={"Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["deleted"])
            delete.assert_called_once_with(member_id, project_id, file_id)
            connection.close()

    def test_member_ai_status_requires_authentication(self):
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/ai/status")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

    def test_member_ai_status_returns_safe_gateway_and_specialist_catalog(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        status = {"enabled": False, "reason": "gateway_disabled", "api_key_configured": False}
        specialists = [{"id": "requirements_analyst", "label": "Requirements analyst", "tools": []}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.model_gateway, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.model_gateway, "capability_status", return_value=status), patch.object(app.model_gateway, "has_consent", return_value=False), patch.object(app.model_gateway, "has_active_consent", return_value=True), patch.object(app.specialist_agents, "list_specialists", return_value=specialists), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/ai/status")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["gateway"], status)
            self.assertFalse(data["consent"])
            self.assertEqual(data["specialists"], specialists)
            self.assertFalse(data["attachments_available_to_ai"])
            self.assertTrue(data["consent_revocable"])
            connection.close()

    def test_member_ai_consent_records_authenticated_member_choice(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        payload = json.dumps({"granted": True}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.model_gateway, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.model_gateway, "record_consent", return_value={"granted": True, "consent_version": app.model_gateway.CONSENT_VERSION, "scope": "project_assistance"}) as record, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/ai/consent", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["granted"])
            record.assert_called_once_with(member_id, True)
            connection.close()

    def test_member_ai_assist_requires_member_owned_project(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        payload = json.dumps({"project_id": project_id, "specialist": "requirements_analyst", "task": "Plan this project"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.model_gateway, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_projects, "get_project", return_value=None) as get_project, patch.object(app.specialist_agents, "run") as run, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/ai/assist", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 404)
            self.assertIn("Project not found", data["error"])
            get_project.assert_called_once_with(member_id, project_id)
            run.assert_not_called()
            connection.close()

    def test_member_ai_assist_returns_disabled_without_provider_approval(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        project = {"project_id": project_id, "title": "Example", "description": "Test", "category": "software", "tags": []}
        payload = json.dumps({"project_id": project_id, "specialist": "requirements_analyst", "task": "Plan this project"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.model_gateway, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_projects, "get_project", return_value=project), patch.object(app.specialist_agents, "run", side_effect=app.model_gateway.GatewayDisabled("AI model service is not enabled and owner-approved.")), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/ai/assist", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 503)
            self.assertEqual(data["code"], "gateway_disabled")
            connection.close()

    def test_member_project_research_search_requires_authenticated_member(self):
        project_id = "22222222-2222-4222-8222-222222222222"
        payload = json.dumps({"provider": "crossref", "query": "modular systems", "limit": 5}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_research, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False), patch.object(app.project_research, "search_project_sources") as search:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/research/search", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            search.assert_not_called()
            connection.close()

    def test_member_project_research_search_uses_authenticated_owner_and_provider(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        sources = [{"source_id": "33333333-3333-4333-8333-333333333333", "title": "A Study", "status": "candidate"}]
        payload = json.dumps({"provider": "crossref", "query": "modular systems", "limit": 4}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_research, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_research, "search_project_sources", return_value=sources) as search, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/research/search", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["sources"], sources)
            search.assert_called_once_with(member_id, project_id, "crossref", "modular systems", 4)
            connection.close()

    def test_member_project_research_source_selection_and_delete_are_owner_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        source_id = "33333333-3333-4333-8333-333333333333"
        payload = json.dumps({"selected": True}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_research, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_research, "select_project_source", return_value=True) as select, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/sources/" + source_id + "/select", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["selected"])
            select.assert_called_once_with(member_id, project_id, source_id, True)
            connection.close()

        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_research, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_research, "delete_project_source", return_value=True) as delete, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/member/projects/" + project_id + "/sources/" + source_id, headers={"Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["deleted"])
            delete.assert_called_once_with(member_id, project_id, source_id)
            connection.close()

    def test_member_workspace_page_exposes_research_source_panel(self):
        status, _, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Research sources", page)
        self.assertIn("Crossref scholarly works", page)
        self.assertIn("arXiv preprints", page)
        self.assertIn("Europe PMC biomedical", page)
        self.assertIn("Add to research plan", page)

    def test_member_project_sources_list_requires_authenticated_owner(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        sources = [{"source_id": "33333333-3333-4333-8333-333333333333", "title": "Reference"}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_research, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_research, "list_project_sources", return_value=sources) as listing, patch.object(app.project_research, "capability_status", return_value={"providers": []}), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/sources")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["sources"], sources)
            listing.assert_called_once_with(member_id, project_id)
            connection.close()

    def test_member_workspace_page_exposes_isolated_code_testing_panel(self):
        status, _, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Isolated code testing", page)
        self.assertIn("Run isolated test", page)
        self.assertIn("Python unit tests", page)
        self.assertIn("JavaScript syntax check", page)

    def test_member_code_sandbox_status_requires_authentication(self):
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/code-sandbox/status")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Sign in", data["error"])
            connection.close()

    def test_member_code_job_creation_uses_authenticated_project_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        job = {"job_id": "33333333-3333-4333-8333-333333333333", "status": "queued"}
        payload = json.dumps({"job_type": "python_syntax", "files": [{"path": "main.py", "content": "print('hello')"}]}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_jobs, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_jobs, "create_code_job", return_value=job) as create, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/code-tests", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 202)
            self.assertEqual(data["job"], job)
            create.assert_called_once_with(member_id, project_id, "python_syntax", [{"path": "main.py", "content": "print('hello')"}])
            connection.close()

    def test_member_code_job_cancel_is_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        job_id = "33333333-3333-4333-8333-333333333333"
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_jobs, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_jobs, "get_code_job", return_value={"status": "queued"}), patch.object(app.project_jobs, "cancel_code_job", return_value=True) as cancel, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/member/projects/" + project_id + "/code-tests/" + job_id, headers={"Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["canceled"])
            cancel.assert_called_once_with(member_id, project_id, job_id)
            connection.close()

    def test_member_code_job_history_and_detail_are_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        job_id = "33333333-3333-4333-8333-333333333333"
        jobs = [{"job_id": job_id, "status": "succeeded"}]
        detail = {"job_id": job_id, "status": "succeeded", "result_json": {"passed": True}}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_jobs, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_jobs, "list_code_jobs", return_value=jobs) as listing, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/code-tests")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["jobs"], jobs)
            listing.assert_called_once_with(member_id, project_id)
            connection.close()

        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_jobs, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_jobs, "get_code_job", return_value=detail) as get_job, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/code-tests/" + job_id)
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["job"], detail)
            get_job.assert_called_once_with(member_id, project_id, job_id)
            connection.close()

    def test_member_can_delete_completed_private_code_test_record(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        job_id = "33333333-3333-4333-8333-333333333333"
        completed = {"job_id": job_id, "status": "succeeded"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_jobs, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_jobs, "get_code_job", return_value=completed) as get_job, patch.object(app.project_jobs, "delete_code_job", return_value=True) as delete, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/member/projects/" + project_id + "/code-tests/" + job_id, headers={"Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["deleted"])
            get_job.assert_called_once_with(member_id, project_id, job_id)
            delete.assert_called_once_with(member_id, project_id, job_id)
            connection.close()

    def test_member_workspace_page_exposes_versioned_artifact_panel(self):
        status, _, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Versioned project artifacts", page)
        self.assertIn("Upload new artifact version", page)
        self.assertIn("Approve draft", page)
        self.assertIn("Mark delivered", page)

    def test_member_project_artifact_list_is_authenticated_and_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        artifacts = [{"artifact_id": "33333333-3333-4333-8333-333333333333", "filename": "main.py", "version": 1}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_artifacts, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_artifacts, "list_artifacts", return_value=artifacts) as listing, patch.object(app.project_artifacts, "capability_status", return_value={"private_versioned_artifacts": True}), patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/artifacts")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["artifacts"], artifacts)
            listing.assert_called_once_with(member_id, project_id)
            connection.close()

    def test_member_project_artifact_upload_uses_private_authenticated_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        boundary = "greenco-artifact-test"
        body = (
            "--" + boundary + "\r\n"
            'Content-Disposition: form-data; name="file"; filename="main.py"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "print('hello')\r\n"
            "--" + boundary + "--\r\n"
        ).encode()
        artifact = {"artifact_id": "33333333-3333-4333-8333-333333333333", "filename": "main.py", "version": 1, "status": "draft"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_artifacts, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_files, "parse_multipart_file", return_value=("main.py", b"print('hello')", "text/plain")) as parse, patch.object(app.project_artifacts, "create_artifact", return_value=artifact) as create, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/artifacts", body=body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary, "Content-Length": str(len(body)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertEqual(data["artifact"], artifact)
            parse.assert_called_once()
            create.assert_called_once_with(member_id, project_id, "main.py", b"print('hello')", source="user")
            connection.close()

    def test_member_project_artifact_approval_and_deletion_are_owner_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        artifact_id = "33333333-3333-4333-8333-333333333333"
        payload = json.dumps({"status": "approved"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_artifacts, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_artifacts, "set_artifact_status", return_value=True) as approve, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/projects/" + project_id + "/artifacts/" + artifact_id + "/status", body=payload, headers={"Content-Type": "application/json", "Content-Length": str(len(payload)), "Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["status"], "approved")
            approve.assert_called_once_with(member_id, project_id, artifact_id, "approved", member_approved=True)
            connection.close()

        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_artifacts, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_artifacts, "delete_artifact", return_value=True) as delete, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/member/projects/" + project_id + "/artifacts/" + artifact_id, headers={"Origin": self.base_url})
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["deleted"])
            delete.assert_called_once_with(member_id, project_id, artifact_id)
            connection.close()

    def test_member_project_artifact_download_is_attachment_only(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        project_id = "22222222-2222-4222-8222-222222222222"
        artifact_id = "33333333-3333-4333-8333-333333333333"
        artifact = {"filename": "main.py", "content": b"print('hello')"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.member_projects, "initialize"), patch.object(app.project_artifacts, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.project_artifacts, "get_artifact", return_value=artifact) as get_artifact, patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/member/projects/" + project_id + "/artifacts/" + artifact_id)
            response = connection.getresponse()
            body = response.read()
            self.assertEqual(response.status, 200)
            self.assertEqual(body, b"print('hello')")
            self.assertEqual(response.getheader("Content-Type"), "application/octet-stream")
            self.assertIn("attachment", response.getheader("Content-Disposition"))
            self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
            get_artifact.assert_called_once_with(member_id, project_id, artifact_id)
            connection.close()

    def test_federation_peer_registry_requires_owner_authentication(self):
        with patch.object(Handler, "authorized", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/admin/federation/peers")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn("Administrator", data["error"])
            connection.close()

    def test_federation_peer_registration_is_owner_only_and_uses_secret_reference(self):
        peer = {
            "company_id": "11111111-1111-4111-8111-111111111111",
            "base_url": "https://peer.example",
            "allowed_hosts": ["peer.example"],
            "concierge_id": "bizconcierge-11111111-1111-4111-8111-111111111111",
        }
        payload = json.dumps({
            "company_id": peer["company_id"],
            "base_url": peer["base_url"],
            "allowed_hosts": peer["allowed_hosts"],
        }).encode()
        with patch.object(Handler, "authorized", return_value=True), patch.object(Handler, "authenticated_email", return_value="owner@greenco.example"), patch.object(app.central_federation_worker, "register_peer", return_value=peer) as register:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/admin/federation/peers", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertEqual(data["peer"], peer)
            register.assert_called_once_with(
                peer["company_id"], peer["base_url"], peer["allowed_hosts"], "owner@greenco.example"
            )
            connection.close()

    def test_federation_peer_revocation_is_owner_only(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(Handler, "authorized", return_value=True), patch.object(Handler, "authenticated_email", return_value="owner@greenco.example"), patch.object(app.central_federation_worker, "revoke_peer", return_value=True) as revoke:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("DELETE", "/api/admin/federation/peers/" + company_id, headers={
                "Origin": self.base_url,
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["revoked"])
            revoke.assert_called_once_with(company_id, "owner@greenco.example")
            connection.close()

    def test_federation_peer_mutations_reject_wrong_http_methods(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        with patch.object(app.central_federation_worker, "register_peer") as register, patch.object(
            app.central_federation_worker, "enqueue_delivery"
        ) as enqueue:
            for method, path in (
                ("PUT", "/api/admin/federation/peers"),
                ("DELETE", "/api/admin/federation/peers/" + company_id + "/messages"),
            ):
                connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
                connection.request(method, path, body=b"{}", headers={
                    "Content-Type": "application/json", "Content-Length": "2",
                })
                response = connection.getresponse()
                response.read()
                self.assertEqual(response.status, 405)
                connection.close()
            register.assert_not_called()
            enqueue.assert_not_called()

    def test_federation_peer_list_returns_only_to_owner(self):
        peers = [{"company_id": "11111111-1111-4111-8111-111111111111", "status": "active"}]
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "list_registered_peers", return_value=peers):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/admin/federation/peers")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["peers"], peers)
            connection.close()

    def test_federation_message_enqueue_requires_active_owner_approved_peer(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        message = {
            "message_id": "22222222-2222-4222-8222-222222222222",
            "message_type": "capability_query",
            "reference_id": "project-1",
            "summary": "Request a capability summary",
            "requested_action": "Return approved capability information",
        }
        payload = json.dumps(message).encode()
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "initialize"), patch.object(app.central_federation_worker.DatabasePeerConfigProvider, "list_peers", return_value={company_id: {}}), patch.object(app.central_federation_worker, "enqueue_delivery", return_value={"message_id": message["message_id"], "status": "queued"}) as enqueue:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/admin/federation/peers/" + company_id + "/messages", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 202)
            self.assertTrue(data["queued"])
            enqueue.assert_called_once_with(company_id, message)
            connection.close()

    def test_federation_queue_status_is_owner_only_and_metadata_only(self):
        rows = [{"queue_id": 1, "message_id": "22222222-2222-4222-8222-222222222222", "status": "queued", "attempts": 0}]
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "list_deliveries", return_value=rows) as listing:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/api/admin/federation/queue?status=queued&limit=25")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["deliveries"], rows)
            listing.assert_called_once_with("queued", 25)
            connection.close()

    def test_federation_dead_letter_retry_requires_owner_and_active_peer(self):
        company_id = "11111111-1111-4111-8111-111111111111"
        message_id = "22222222-2222-4222-8222-222222222222"
        delivery = {"message_id": message_id, "status": "queued"}
        with patch.object(Handler, "authorized", return_value=True), patch.object(app.central_federation_worker, "retry_dead_letter", return_value=delivery) as retry:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/admin/federation/peers/" + company_id + "/messages/" + message_id + "/retry")
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["delivery"], delivery)
            retry.assert_called_once_with(company_id, message_id)
            connection.close()

    def test_creator_studio_page_is_served_with_capability_disclosures(self):
        status, _, body = self.get("/creator-studio")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Create from scratch", page)
        self.assertIn("Picture or drawing to model", page)
        self.assertIn("AutoCAD", page)
        self.assertIn("Plant safety boundary", page)
        self.assertIn("file itself is not uploaded or analyzed", page)

    def test_creator_capability_endpoint_reports_beta_boundaries(self):
        status, _, body = self.get("/api/creator/capabilities")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["agent"], "greenco-creator-agent")
        self.assertFalse(data["connected_runtime"]["vision_model"])
        self.assertFalse(data["connected_runtime"]["live_plant_control"])
        adapter_ids = {item["adapter_id"] for item in data["integration_adapters"]}
        self.assertIn("autocad", adapter_ids)
        self.assertIn("opc_ua", adapter_ids)
        self.assertFalse(data["integration_status"]["live_plant_writes_enabled"])

    def test_creator_plan_api_returns_from_scratch_plan(self):
        payload = json.dumps({
            "mode": "from_scratch",
            "title": "Factory scheduling",
            "description": "Create a factory workflow scheduling system.",
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/plan", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(data["plan"]["mode"], "from_scratch")
            self.assertFalse(data["plan"]["capability_status"]["production_deployment"])
            connection.close()

    def test_creator_learning_api_requires_opt_in_and_returns_aggregate(self):
        payload = json.dumps({
            "mode": "workflow_automation", "outcome": "success",
            "consent": True, "share_aggregate": True,
            "learning_tags": ["successful_validation"],
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/learning/observe", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertTrue(data["recorded"])
            self.assertEqual(data["scope"], "anonymous_aggregate")
            connection.close()

    def test_creator_model_api_returns_openscad_starter(self):
        payload = json.dumps({
            "mode": "technical_specs",
            "title": "Test enclosure",
            "description": "Create a simple rectangular enclosure blank.",
            "geometry": "box",
            "dimensions_mm": {"length": 100, "width": 60, "height": 30},
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/model", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["created"])
            self.assertTrue(data["artifact"]["filename"].endswith(".scad"))
            self.assertIn("cube([length, width, height]", data["artifact"]["source"])
            connection.close()

    def test_creator_model_api_blocks_live_plant_writes(self):
        payload = json.dumps({
            "mode": "plant_integration",
            "title": "PLC update",
            "description": "Plan a plant controller update.",
            "requested_access": "proposed_write",
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/plan", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("not available", data["error"])
            connection.close()

    def test_creator_api_rejects_cross_origin_request(self):
        payload = json.dumps({
            "mode": "from_scratch", "title": "Workflow",
            "description": "Create a workflow system.",
        }).encode()
        with patch("app.rate_limited", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/creator/plan", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Origin": "https://attacker.example",
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 403)
            self.assertIn("Cross-origin", data["error"])
            connection.close()

    def test_health_endpoint_reports_service_and_version(self):
        status, headers, body = self.get("/health")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "greenco-concierge")
        self.assertIn("version", data)
        self.assertIn("application/json", headers.get("Content-Type", ""))

    def test_status_endpoint_reports_truthful_capabilities(self):
        status, headers, body = self.get("/api/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["uptime_seconds"], 0)
        self.assertTrue(data["capabilities"]["dashboard"])
        self.assertTrue(data["capabilities"]["live_process_health"])
        self.assertFalse(data["capabilities"]["authentication"])
        self.assertFalse(data["capabilities"]["persistent_storage"])
        self.assertFalse(data["capabilities"]["ai_concierge_agent"])
        self.assertFalse(data["capabilities"]["task_management"])
        self.assertTrue(data["capabilities"]["creator_agent_planning"])
        self.assertTrue(data["capabilities"]["creator_parametric_openscad_export"])
        self.assertFalse(data["capabilities"]["creator_vision_model"])
        self.assertFalse(data["capabilities"]["creator_live_plant_control"])
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_dashboard_is_served_and_warns_against_confidential_data(self):
        status, headers, body = self.get("/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("GREENCO", page)
        self.assertIn("Do not enter confidential information", page)
        self.assertIn("My Concierge", page)
        self.assertIn("/member", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_concierge_launcher_hides_widget_until_opened(self):
        status, _, body = self.get("/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="greenco-concierge-frame"', page)
        self.assertIn('style="display:none;position:fixed;right:16px;bottom:16px', page)
        self.assertIn("greenco-concierge-frame').style.display='block'", page)

    def test_rate_limit_buckets_are_isolated_by_purpose(self):
        client = "rate-test-isolated-client"
        self.assertFalse(rate_limited(client, bucket_name="one", maximum=1))
        self.assertTrue(rate_limited(client, bucket_name="one", maximum=1))
        self.assertFalse(rate_limited(client, bucket_name="two", maximum=1))

    def test_index_alias_serves_dashboard(self):
        status, _, body = self.get("/index.html")
        self.assertEqual(status, 200)
        self.assertIn(b"GREENCO", body)
        self.assertIn(b"Discover. Connect. Create.", body)

    def test_member_login_reports_five_minute_lockout_after_three_failures(self):
        payload = json.dumps({"email": "member@example.com", "password": "wrong-password"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(
            app.member_accounts, "login_with_lockout",
            return_value={"member_id": None, "locked": True, "retry_after_seconds": 300}
        ):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/login", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 429)
            self.assertEqual(data["retry_after_seconds"], 300)
            self.assertIn("five-minute", data["error"])
            connection.close()

    def test_member_login_failure_reports_remaining_attempts(self):
        payload = json.dumps({"email": "member@example.com", "password": "wrong-password"}).encode()
        with patch.object(app.member_accounts, "initialize"), patch.object(
            app.member_accounts, "login_with_lockout",
            return_value={"member_id": None, "locked": False, "retry_after_seconds": 0, "failed_attempts": 2}
        ):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/login", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertEqual(data["failed_attempts_remaining"], 1)
            connection.close()

    def test_member_login_lockout_policy_is_three_attempts_and_five_minutes(self):
        self.assertEqual(app.member_accounts.LOGIN_MAX_FAILURES, 3)
        self.assertEqual(app.member_accounts.LOGIN_COOLDOWN_SECONDS, 300)

    def test_member_forgot_password_returns_neutral_message(self):
        payload = json.dumps({"email": "member@example.com"}).encode()
        with patch("app.rate_limited", return_value=False), patch.object(
            app.member_accounts, "initialize"
        ), patch.object(app.member_accounts, "request_password_reset", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/password/forgot", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertIn("If an account matches", data["message"])
            connection.close()

    def test_member_password_reset_revokes_sessions_through_service(self):
        payload = json.dumps({"token": "x" * 64, "password": "a-secure-new-password"}).encode()
        with patch("app.rate_limited", return_value=False), patch.object(
            app.member_accounts, "initialize"
        ), patch.object(app.member_accounts, "reset_password", return_value=True) as reset:
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("POST", "/api/member/password/reset", body=payload, headers={
                "Content-Type": "application/json", "Content-Length": str(len(payload)),
                "Host": "127.0.0.1:%s" % self.server.server_address[1],
            })
            response = connection.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["password_reset"])
            reset.assert_called_once()
            connection.close()

    def test_member_portal_exposes_forgot_password_and_backup_code_recovery(self):
        status, headers, body = self.get("/member")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn('id="forgot-password"', page)
        self.assertIn('id="backup-recovery"', page)
        self.assertIn('id="generate-recovery-codes"', page)
        self.assertIn('content="no-referrer"', page)
        self.assertIn("/api/member/password/recover", page)

    def test_owner_login_unconfigured_returns_one_clean_response(self):
        with patch.object(app.owner_auth, "configured", return_value=False):
            connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
            connection.request("GET", "/auth/login")
            response = connection.getresponse()
            self.assertEqual(response.status, 503)
            self.assertIn(b"Owner sign-in is not configured", response.read())
            connection.close()

    def test_huggingface_shortcut_redirects_to_profile(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("GET", "/huggingface")
        response = connection.getresponse()
        self.assertEqual(response.status, 302)
        self.assertEqual(response.getheader("Location"), "https://huggingface.co/KingGreenland")
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        self.assertEqual(response.read(), b"")
        connection.close()

    def test_programs_page_includes_browser_local_demos(self):
        status, headers, body = self.get("/programs")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Business Assistant", page)
        self.assertIn("Research question builder", page)
        self.assertIn("Frequency pattern explorer", page)
        self.assertIn("do not call an AI API", page)
        self.assertIn("gc-make-biz", page)
        self.assertIn("gc-make-research", page)
        self.assertIn("gc-plot", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_concierge_character_studio_supports_customizable_character_downloads(self):
        status, headers, body = self.get("/concierge-avatar")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Create Your Concierge", page)
        self.assertIn('value="dog"', page)
        self.assertIn('value="cat"', page)
        self.assertIn('value="dragon"', page)
        self.assertIn('id="download"', page)
        self.assertIn('id="import"', page)
        self.assertIn("GreenCoConciergeCharacter", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_greenmail_is_served_with_greenmail_identity_and_draft_controls(self):
        status, headers, body = self.get("/email")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Greenmail", page)
        self.assertIn("Prepare draft", page)
        self.assertIn("Insert formal email template", page)
        self.assertIn("Open in email app", page)
        self.assertIn("username@greenmail.com", page)
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_greenmail_canonical_route_serves_same_service(self):
        status, _, body = self.get("/greenmail")
        self.assertEqual(status, 200)
        self.assertIn(b"Greenmail", body)
        self.assertIn(b"@greenmail.com", body)

    def test_email_status_reports_available_draft_paths_without_claiming_mailbox_access(self):
        status, _, body = self.get("/api/email/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(data["providers"]["draft_composition"])
        self.assertEqual(data["service"], "greenmail")
        self.assertEqual(data["address_format"], "username@greenmail.com")
        self.assertFalse(data["providers"]["domain_control_verified"])
        self.assertFalse(data["providers"]["greenmail_mailbox_provisioning_active"])
        self.assertFalse(data["providers"]["greenmail_inbound_mail_active"])
        self.assertFalse(data["mailbox_access"])
        self.assertEqual(data["send_policy"], "owner_authorized_only")

    def test_email_studio_exposes_owner_only_send_control(self):
        status, _, body = self.get("/email")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Send through Greenmail (owner only)", page)
        self.assertIn("/api/email/send", page)

    def test_email_send_api_rejects_unauthenticated_visitors(self):
        payload = json.dumps({
            "to": "client@example.com", "subject": "Test", "body": "Test message"
        }).encode()
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("POST", "/api/email/send", body=payload, headers={
            "Content-Type": "application/json", "Content-Length": str(len(payload)),
            "Host": "127.0.0.1:%s" % self.server.server_address[1],
        })
        response = connection.getresponse()
        data = json.loads(response.read())
        self.assertEqual(response.status, 401)
        self.assertIn("Administrator authentication required", data["error"])
        connection.close()

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/not-a-route", timeout=3)
        self.assertEqual(error.exception.code, 404)
        self.assertEqual(error.exception.read().decode("utf-8"), "Page not found")


if __name__ == "__main__":
    unittest.main()
