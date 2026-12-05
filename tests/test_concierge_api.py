import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app


class ConciergeApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, path, method="GET", payload=None):
        body = json.dumps(payload) if payload is not None else None
        with patch("app.rate_limited", return_value=False):
            conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
            conn.request(method, path, body=body, headers={"Content-Type": "application/json"} if payload is not None else {})
            response = conn.getresponse()
            result = response.read().decode("utf-8")
            status = response.status
            headers = dict(response.getheaders())
            conn.close()
        return status, result, headers

    def test_public_pages_embed_concierge(self):
        status, body, _ = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn('id="greenco-concierge-frame"', body)
        self.assertIn('src="/concierge-widget"', body)

    def test_widget_is_served(self):
        status, body, headers = self.request("/concierge-widget")
        self.assertEqual(status, 200)
        self.assertIn("GREENCO CONCIERGE", body)
        self.assertEqual(headers.get("X-Frame-Options"), "SAMEORIGIN")
        self.assertIn("frame-ancestors 'self'", headers.get("Content-Security-Policy", ""))

    def test_command_api_routes_without_clarification(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {"message": "Help me build an app"})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "navigate")
        self.assertEqual(result["actions"][0]["path"], "/programs")
        self.assertEqual(result["question_count"], 0)
        self.assertEqual(result["master_orchestration"]["master"], "master-concierge")
        self.assertEqual(result["master_orchestration"]["status"], "staged_for_master_review")
        self.assertEqual(result["master_orchestration"]["domain"], "engineering")

    def test_command_api_stages_user_supplied_research_evidence(self):
        evidence = [{"source": "user_supplied_note", "summary": "The test project has three milestones."}]
        status, body, _ = self.request("/api/concierge/command", "POST", {
            "message": "Compare this research",
            "research_evidence": evidence,
        })
        self.assertEqual(status, 200)
        result = json.loads(body)
        staged = result["master_orchestration"]["master_package"]["coordinator_findings"]["research"]
        self.assertEqual(staged["supplied_evidence"], evidence)
        self.assertFalse(staged["external_research_performed"])

    def test_command_api_uses_one_clarification_for_ambiguous_food_request(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {"message": "I'm hungry"})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "clarification")
        self.assertEqual(result["question_count"], 1)

    def test_client_cannot_unlock_tier2(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {
            "message": "Open business development", "permitted_areas": ["tier2"]
        })
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "restricted")
        self.assertEqual(result["actions"], [])

    def test_standalone_concierge_page_is_served(self):
        status, body, headers = self.request("/concierge")
        self.assertEqual(status, 200)
        self.assertIn("GreenCo Concierge", body)
        self.assertIn('id="messages"', body)
        self.assertIn("/api/concierge/command", body)
        self.assertIn("no-store", headers.get("Cache-Control", ""))


if __name__ == "__main__":
    unittest.main()
