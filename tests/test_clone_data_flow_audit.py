import tempfile
import unittest
from pathlib import Path

import clone_data_flow_audit as audit


class CloneDataFlowAuditTests(unittest.TestCase):
    def test_finds_https_outbound_sink_and_only_reports_host(self):
        source = '''
import urllib.request
import os
ENDPOINT = "https://example.invalid/private/path?token=never-print-this"
def send():
    return urllib.request.urlopen(ENDPOINT)
API_KEY = os.environ.get("VENDOR_API_KEY")
'''
        result = audit.scan_source_text(source, "sample.py")
        self.assertEqual(result["status"], "scanned")
        self.assertIn("urllib.request", result["network_imports"])
        self.assertEqual(result["url_hosts"], ["example.invalid"])
        self.assertEqual(result["environment_keys"], ["VENDOR_API_KEY"])
        self.assertEqual(result["secret_like_environment_keys"], ["VENDOR_API_KEY"])
        self.assertEqual(result["outbound_calls"][0]["call"], "urllib.request.urlopen")
        serialized = repr(result)
        self.assertNotIn("never-print-this", serialized)
        self.assertNotIn("/private/path", serialized)

    def test_finds_smtp_delivery_surface(self):
        result = audit.scan_source_text(
            "import smtplib\nsmtp = smtplib.SMTP(host, port)\nsmtp.send_message(message)",
            "email_service.py",
        )
        self.assertIn("smtplib", result["network_imports"])
        self.assertEqual(
            {item["call"] for item in result["outbound_calls"]},
            {"smtplib.SMTP", "smtp.send_message"},
        )


    def test_finds_http_client_subprocess_and_external_sdk_surfaces(self):
        source = '''
import http.client
import subprocess
from render import RenderAsync
connection = http.client.HTTPSConnection("render.example")
subprocess.run(["curl", "https://example.invalid/data"])
os.system("wget https://example.invalid/other")
RenderAsync()
'''
        result = audit.scan_source_text(source, "external_surfaces.py")
        self.assertIn("http.client", result["network_imports"])
        self.assertIn("subprocess", result["network_imports"])
        self.assertIn("render", result["network_imports"])
        calls = {item["call"] for item in result["outbound_calls"]}
        self.assertIn("http.client.HTTPSConnection", calls)
        self.assertIn("subprocess.run", calls)
        self.assertIn("os.system", calls)

    def test_parse_errors_are_reported_without_execution(self):
        result = audit.scan_source_text("def broken(:\n  pass", "broken.py")
        self.assertEqual(result["status"], "parse_error")
        self.assertFalse(result["outbound_calls"])

    def test_legacy_knowledge_seeders_have_no_network_imports_or_sinks(self):
        root = Path(__file__).resolve().parents[1]
        for relative in (
            "scripts/seed_kjv_knowledge.py",
            "scripts/seed_us_business_knowledge.py",
        ):
            with self.subTest(path=relative):
                result = audit.scan_source_text((root / relative).read_text(encoding="utf-8"), relative)
                self.assertEqual(result["status"], "scanned")
                self.assertEqual(result["network_imports"], [])
                self.assertEqual(result["outbound_calls"], [])


    def test_full_clone_source_inventory_reports_known_outbound_surfaces(self):
        root = Path(__file__).resolve().parents[1]
        report = audit.scan_repository(root)
        self.assertEqual(report["status"], "completed")
        self.assertGreater(report["python_source_count"], 0)
        self.assertGreater(report["outbound_surface_count"], 0)
        paths = {item["path"] for item in report["outbound_surfaces"]}
        expected = {
            "connection_checker_fetch.py", "central_concierge_connector.py",
            "email_service.py", "finance_data.py", "model_gateway.py",
            "sandbox_runner.py", "scripts/postgres_backup.py", "video_worker_client.py",
            "greenco_clone_interface_client.py", "greenco_clone_mcp_bridge.py",
        }
        self.assertTrue(expected.issubset(paths), sorted(expected - paths))
        self.assertTrue(all(value is False for value in report["safety"].values()))

    def test_repository_scan_never_claims_runtime_observation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "client.py").write_text(
                'import urllib.request\nURL = "https://example.invalid/api"\n'
                'urllib.request.urlopen(URL)\n',
                encoding="utf-8",
            )
            (root / "tests").mkdir()
            (root / "tests" / "ignored.py").write_text(
                "import socket\nsocket.create_connection(('bad', 1))",
                encoding="utf-8",
            )
            (root / "browser_tests").mkdir()
            (root / "browser_tests" / "ignored.py").write_text(
                "import requests\nrequests.get('https://example.invalid')",
                encoding="utf-8",
            )
            report = audit.scan_repository(root)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["python_source_count"], 1)
        self.assertEqual(report["outbound_surface_count"], 1)
        self.assertTrue(all(value is False for value in report["safety"].values()))
        self.assertIn("Static analysis", report["limitations"][0])


if __name__ == "__main__":
    unittest.main()
