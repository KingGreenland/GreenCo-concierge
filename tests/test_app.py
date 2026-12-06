import json
import http.client
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
from urllib.error import HTTPError

from app import Handler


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

    def get(self, path):
        with urlopen(self.base_url + path, timeout=3) as response:
            return response.status, response.headers, response.read()

    def test_health_endpoint_reports_service_and_version(self):
        status, headers, body = self.get("/health")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "greenco-concierge")
        self.assertIn("version", data)
        self.assertIn("application/json", headers.get("Content-Type", ""))

    def test_status_endpoint_reports_truthful_capabilities(self):
        with patch.dict("os.environ", {"ORCHESTRATION_ENABLED": "false", "INTAKE_ENABLED": "false"}):
            status, headers, body = self.get("/api/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(data["uptime_seconds"], 0)
        self.assertTrue(data["capabilities"]["website"])
        self.assertTrue(data["capabilities"]["responsive_navigation"])
        self.assertIn("owner_authentication", data["capabilities"])
        self.assertFalse(data["capabilities"]["ai_agent_runtime"])
        self.assertFalse(data["capabilities"]["inquiry_storage"])
        self.assertFalse(data["capabilities"]["task_orchestration"])
        self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_homepage_is_served_and_marks_demo_features_as_local(self):
        status, headers, body = self.get("/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("GreenCo", page)
        self.assertIn("local preview", page)
        self.assertIn("not published", page)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_index_alias_serves_dashboard(self):
        status, _, body = self.get("/index.html")
        self.assertEqual(status, 200)
        self.assertIn(b"Discover. Connect. Create.", body)

    def test_huggingface_shortcut_redirects_to_profile(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=3)
        connection.request("GET", "/huggingface")
        response = connection.getresponse()
        self.assertEqual(response.status, 302)
        self.assertEqual(response.getheader("Location"), "https://huggingface.co/KingGreenland")
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        response.read()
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

    def test_orchestration_is_disabled_by_default(self):
        with patch.dict("os.environ", {"ORCHESTRATION_ENABLED": "false"}):
            status, _, body = self.get("/api/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertFalse(data["capabilities"]["task_orchestration"])
        self.assertFalse(data["capabilities"]["resource_registry"])
        self.assertFalse(data["capabilities"]["worker_registry"])
        self.assertFalse(data["capabilities"]["automatic_dispatch"])

    def test_orchestration_registry_requires_owner_authentication(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/api/admin/orchestration", timeout=3)
        self.assertEqual(error.exception.code, 401)

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/not-a-route", timeout=3)
        self.assertEqual(error.exception.code, 404)
        self.assertEqual(error.exception.read().decode("utf-8"), "Page not found")


if __name__ == "__main__":
    unittest.main()
