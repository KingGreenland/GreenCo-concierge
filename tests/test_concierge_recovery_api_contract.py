from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ConciergeRecoveryApiContractTests(unittest.TestCase):
    def test_member_api_has_authenticated_export_and_staged_inspection(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"/api/member/recovery/export"', app)
        self.assertIn('"/api/member/recovery/restore/inspect"', app)
        self.assertIn("verify_member_password(member_id, payload.get(\"current_password\"))", app)
        self.assertIn('staged_only": True', app)
        self.assertIn('Current server-side licenses and permissions remain authoritative.', app)

    def test_member_portal_exposes_recovery_export_and_inspection(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        self.assertIn('id="concierge-recovery"', page)
        self.assertIn('id="recovery-export"', page)
        self.assertIn('id="recovery-inspect"', page)
        self.assertIn('api("/api/member/recovery/export"', page)
        self.assertIn('api("/api/member/recovery/restore/inspect"', page)
        self.assertIn("Store the archive and its recovery secret separately", page)


if __name__ == "__main__":
    unittest.main()
