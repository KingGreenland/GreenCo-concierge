import json
import http.client
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import urlopen

import app
from app import Handler

class BusinessMatrixAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # HTTP route fixtures mock component stores; schema readiness is a separate
        # production preflight and must be explicitly stubbed in these unit tests.
        cls._schema_preflight = patch.object(
            app.database, "verify_tables_read_only",
            return_value={"ready": True, "tables_checked": [], "schema_creation": "not_performed"},
        )
        cls._schema_preflight.start()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls._schema_preflight.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        headers = {"Content-Type": "application/json"} if body is not None else {}
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        data = json.loads(response.read())
        status = response.status
        connection.close()
        return status, data

    def test_business_matrix_list_requires_member_session(self):
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            status, data = self.request("GET", "/api/business-matrices")
        self.assertEqual(status, 401)
        self.assertIn("Sign in", data["error"])

    def test_business_matrix_list_is_member_scoped(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        matrices = [{"company_id": "22222222-2222-4222-8222-222222222222", "business_name": "Example"}]
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_tenants, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.business_tenants, "list_businesses", return_value=matrices) as listing, patch("app.rate_limited", return_value=False):
            status, data = self.request("GET", "/api/business-matrices")
        self.assertEqual(status, 200)
        self.assertEqual(data["business_matrices"], matrices)
        listing.assert_called_once_with(member_id)

    def test_business_matrix_creation_requires_login(self):
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            status, data = self.request("POST", "/api/business-matrices", {"business_name": "Example"})
        self.assertEqual(status, 401)
        self.assertIn("Sign in", data["error"])

    def test_business_matrix_creation_records_initial_owner(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        matrix = {"company_id": "22222222-2222-4222-8222-222222222222", "role": "owner"}
        payload = {"business_name": "Example Manufacturing", "concierge_name": "Example Concierge"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_tenants, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.business_tenants, "create_business", return_value=matrix) as create, patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.member_commercial, "associate_creation"), patch("app.rate_limited", return_value=False):
            status, data = self.request("POST", "/api/business-matrices", payload)
        self.assertEqual(status, 201)
        self.assertTrue(data["created"])
        create.assert_called_once_with(member_id, payload)

    def test_cross_origin_business_matrix_update_is_rejected(self):
        company_id = "22222222-2222-4222-8222-222222222222"
        body = json.dumps({"plant_automation_enabled": True}).encode()
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        with patch("app.rate_limited", return_value=False):
            connection.request("PATCH", "/api/business-matrices/" + company_id, body=body, headers={
                "Content-Type": "application/json", "Content-Length": str(len(body)),
                "Origin": "https://attacker.example",
            })
            response = connection.getresponse()
            data = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertIn("Cross-origin", data["error"])
        connection.close()

    def test_business_matrix_update_requires_login(self):
        company_id = "22222222-2222-4222-8222-222222222222"
        with patch.object(app.member_accounts, "initialize"), patch.object(Handler, "member_id", return_value=None), patch("app.rate_limited", return_value=False):
            status, data = self.request("PATCH", "/api/business-matrices/" + company_id, {"plant_automation_enabled": True})
        self.assertEqual(status, 401)
        self.assertIn("Sign in", data["error"])

    def test_business_matrix_update_uses_authenticated_member(self):
        member_id = "11111111-1111-4111-8111-111111111111"
        company_id = "22222222-2222-4222-8222-222222222222"
        matrix = {"company_id": company_id, "plant_automation_enabled": True}
        payload = {"plant_automation_enabled": True, "concierge_name": "Local Concierge"}
        with patch.object(app.member_accounts, "initialize"), patch.object(app.business_tenants, "initialize"), patch.object(Handler, "member_id", return_value=member_id), patch.object(app.member_commercial, "ensure_member"), patch.object(app.member_commercial, "has_permission", return_value=True), patch.object(app.business_tenants, "update_settings", return_value=matrix) as update, patch("app.rate_limited", return_value=False):
            status, data = self.request("PATCH", "/api/business-matrices/" + company_id, payload)
        self.assertEqual(status, 200)
        self.assertTrue(data["updated"])
        update.assert_called_once_with(member_id, company_id, payload)

if __name__ == "__main__":
    unittest.main()
