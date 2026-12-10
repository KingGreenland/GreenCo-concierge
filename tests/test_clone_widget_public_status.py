from pathlib import Path
import unittest


class CloneWidgetPublicStatusTests(unittest.TestCase):
    def test_public_widget_uses_only_minimal_availability_not_private_status(self):
        html = Path("concierge-widget.html").read_text(encoding="utf-8")
        self.assertIn("/api/clone-interface/availability", html)
        self.assertIn("/api/clone-interface/command", html)
        self.assertNotIn("/api/clone-interface/status", html)


if __name__ == "__main__":
    unittest.main()
