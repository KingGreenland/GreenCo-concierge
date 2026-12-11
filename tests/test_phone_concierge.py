import unittest
from pathlib import Path
from types import SimpleNamespace

import app

ROOT = Path(__file__).resolve().parents[1]

class PhoneConciergeTests(unittest.TestCase):
    def test_phone_page_uses_clone_only_routes(self):
        source = (ROOT / "phone-concierge.html").read_text(encoding="utf-8")
        self.assertIn("/api/clone-interface/availability", source)
        self.assertIn("/api/clone-interface/command", source)
        self.assertIn("greenco-concierge-evolution-test", source)
        self.assertIn("master_concierge_connected===false", source)

    def test_same_origin_without_owner_session_is_not_authorized(self):
        checker = SimpleNamespace(
            headers={"Origin": "https://clone.example", "Host": "clone.example"},
            clone_interface_token_authorized=lambda: False,
            authorized=lambda: False,
            same_origin_request=lambda: True,
        )
        self.assertFalse(app.Handler.clone_interface_authorized(checker))

    def test_owner_session_and_same_origin_authorize_clone_interface(self):
        checker = SimpleNamespace(
            headers={"Origin": "https://clone.example", "Host": "clone.example"},
            clone_interface_token_authorized=lambda: False,
            authorized=lambda: True,
            same_origin_request=lambda: True,
        )
        self.assertTrue(app.Handler.clone_interface_authorized(checker))

    def test_trusted_service_token_is_an_explicit_alternative(self):
        checker = SimpleNamespace(
            headers={},
            clone_interface_token_authorized=lambda: True,
            authorized=lambda: False,
            same_origin_request=lambda: False,
        )
        self.assertTrue(app.Handler.clone_interface_authorized(checker))

    def test_voice_input_and_read_aloud_are_optional(self):
        source = (ROOT / "phone-concierge.html").read_text(encoding="utf-8")
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", source)
        self.assertIn("speechSynthesis", source)
        self.assertIn("Review the transcript", source)

    def test_phone_manifest_is_installable(self):
        manifest = (ROOT / "phone-concierge.webmanifest").read_text(encoding="utf-8")
        self.assertIn('"start_url": "/phone-concierge"', manifest)
        self.assertIn('"display": "standalone"', manifest)

    def test_server_allows_microphone_only_for_concierge_surfaces(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('request_path in {"/concierge-widget", "/phone-concierge"}', source)
        self.assertIn('allow="clipboard-read; clipboard-write; microphone"', source)
        self.assertIn('path == "/phone-concierge"', source)
        self.assertIn('elif path == "/phone-concierge":\n            if not self.authorized():', source)
        self.assertIn('return self.clone_interface_token_authorized() or (', source)
        self.assertIn('self.authorized() and self.same_origin_request()', source)

if __name__ == "__main__":
    unittest.main()
