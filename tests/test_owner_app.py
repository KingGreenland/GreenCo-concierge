import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class OwnerAppPwaTests(unittest.TestCase):
    def test_manifest_is_valid_and_installable(self):
        manifest = json.loads((ROOT / "owner-app.webmanifest").read_text())
        self.assertEqual(manifest["start_url"], "/owner-app")
        self.assertEqual(manifest["display"], "standalone")
        self.assertTrue(manifest["icons"])

    def test_owner_console_uses_existing_owner_auth(self):
        page = (ROOT / "owner-app.html").read_text()
        self.assertIn("/api/admin/auth-check", page)
        self.assertIn("/auth/login", page)
        self.assertIn("/auth/logout", page)
        self.assertNotIn("TEMP_CONCIERGE_CHAT_TOKEN", page)

    def test_owner_console_links_to_development_concierge_functions(self):
        page = (ROOT / "owner-app.html").read_text()
        for path in (
            "/concierge-chat", "/temporary-concierge", "/admin",
            "/api/admin/coordination/governance",
            "/api/admin/coordination/network",
            "/api/admin/coordination/assignments",
            "/api/admin/coordination/performance",
            "/api/admin/coordination/work-orders",
            "/api/admin/coordination/packages",
        ):
            self.assertIn(path, page)

    def test_app_does_not_cache_private_pages(self):
        page = (ROOT / "owner-app.html").read_text()
        self.assertIn("Deliberately no service worker", page)
        self.assertIn('cache:"no-store"', page)

    def test_icon_is_svg(self):
        icon = (ROOT / "owner-app-icon.svg").read_text()
        self.assertIn("<svg", icon)
        self.assertIn("</svg>", icon)


if __name__ == "__main__":
    unittest.main()
