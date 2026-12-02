import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app


class ConciergeHTTPTests(unittest.TestCase):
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

    def request(self, path):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read().decode("utf-8")
        headers = dict(response.getheaders())
        connection.close()
        return response.status, headers, body

    def test_homepage_is_served(self):
        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("GreenCo Concierge", body)
        self.assertEqual(headers.get("Content-Type"), "text/html; charset=utf-8")

    def test_privacy_and_terms_pages(self):
        for path, expected in (("/privacy", "Privacy notice"), ("/terms", "Website terms")):
            with self.subTest(path=path):
                status, _, body = self.request(path)
                self.assertEqual(status, 200)
                self.assertIn(expected, body)

    def test_health_and_status_are_honest_about_disabled_features(self):
        for path in ("/health", "/api/status"):
            with self.subTest(path=path):
                status, headers, body = self.request(path)
                payload = json.loads(body)
                self.assertEqual(status, 200)
                self.assertEqual(payload["status"], "ok")
                self.assertFalse(payload["capabilities"]["inquiry_storage"])
                self.assertFalse(payload["capabilities"]["accounts"])
                self.assertFalse(payload["capabilities"]["payments"])
                self.assertFalse(payload["capabilities"]["ai_agent_runtime"])
                self.assertIn("no-store", headers.get("Cache-Control", ""))

    def test_unknown_route_returns_404(self):
        status, _, body = self.request("/not-a-real-page")
        self.assertEqual(status, 404)
        self.assertEqual(body, "Page not found")

    def test_security_headers_are_present(self):
        status, headers, _ = self.request("/")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src 'self'", headers.get("Content-Security-Policy", ""))
        self.assertIn("geolocation=()", headers.get("Permissions-Policy", ""))


if __name__ == "__main__":
    unittest.main()
