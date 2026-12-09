import unittest
from pathlib import Path


class GreenCoWebsiteClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1] / "website"

    def test_static_client_has_only_public_clone_endpoint_configuration(self):
        config = (self.root / "config.js").read_text(encoding="utf-8")
        self.assertIn("GREENCO_CLONE_PUBLIC_URL", config)
        self.assertNotIn("GREENCO_CLONE_INTERFACE_TOKEN", config)
        self.assertNotIn("DATABASE_URL", config)
        self.assertNotIn("password", config.lower())

    def test_website_embeds_the_clone_widget_as_its_brain_interface(self):
        html = (self.root / "index.html").read_text(encoding="utf-8")
        script = (self.root / "site.js").read_text(encoding="utf-8")
        self.assertIn('id="concierge"', html)
        self.assertIn('allow="microphone; clipboard-read; clipboard-write"', html)
        self.assertIn('frame.src = base + "/concierge-widget"', script)
        self.assertIn('event.origin !== base', script)
        self.assertIn('event.data.type === "greenco-concierge-navigate"', script)
        self.assertIn('target.origin !== base', script)

    def test_website_does_not_duplicate_concierge_runtime_or_agent_logic(self):
        html = (self.root / "index.html").read_text(encoding="utf-8")
        script = (self.root / "site.js").read_text(encoding="utf-8")
        self.assertNotIn("greenco_agent_communication", html + script)
        self.assertNotIn("DATABASE_URL", html + script)
        self.assertNotIn("GREENCO_CLONE_INTERFACE_TOKEN", html + script)


if __name__ == "__main__":
    unittest.main()
