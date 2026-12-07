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
        page = (ROOT / "owner-console.html").read_text()
        self.assertIn("/api/admin/auth-check", page)
        self.assertIn("/auth/login", page)
        self.assertIn("/auth/logout", page)
        self.assertIn('credentials:"same-origin"', page)
        self.assertIn('cache:"no-store"', page)

    def test_console_exposes_real_concierge_and_coordinator_interfaces(self):
        page = (ROOT / "owner-console.html").read_text()
        for path in (
            "/concierge-chat", "/temporary-concierge", "/admin",
            "/api/status", "/api/admin/coordination/governance",
            "/api/admin/coordination/network",
            "/api/admin/coordination/assignments",
            "/api/admin/coordination/performance",
            "/api/admin/coordination/work-orders",
            "/api/admin/coordination/packages",
            "/api/admin/coordination/coordinate",
            "/api/admin/coordination/route",
            "/api/admin/coordination/scale-request",
            "/api/agent/evolution/status",
            "/api/admin/agent/evolution/proposals",
            "/api/admin/advancement/reviews",
            "/api/admin/coordination/worker-notes",
        ):
            self.assertIn(path, page)

    def test_console_exposes_internal_testing_assessment(self):
        page = (ROOT / "owner-console.html").read_text()
        self.assertIn('href="#testing"', page)
        self.assertIn('id="testing"', page)
        self.assertIn("/api/admin/internal-testing/assessment", page)
        self.assertIn("/api/admin/internal-testing/run-offline", page)
        self.assertIn("Run GreenCo tests", page)
        self.assertIn("Offline and synthetic test results", page)
        self.assertIn('id="internalTestingAssessment"', page)
        self.assertIn("Modules needing classification", page)
        self.assertIn("does not execute production code", page)
        self.assertIn("/api/admin/internal-testing/database-read-only", page)
        self.assertIn("/api/admin/internal-testing/capacity-smoke", page)
        self.assertIn("five-request check", page)
        self.assertIn("127.0.0.1 only", page)
        self.assertIn("/api/admin/internal-testing/network-probe", page)
        self.assertIn("/api/admin/internal-testing/events", page)
        self.assertIn('id="runNetworkProbe"', page)
        self.assertIn("No subnet scan", page)
        self.assertIn("SELECT only", page)

    def test_console_exposes_owner_advance_proposal_and_decision_controls(self):
        page = (ROOT / "owner-console.html").read_text()
        for control in (
            'id="advancementAiId"', 'id="advancementRank"',
            'id="advancementPeriodStart"', 'id="advancementPeriodEnd"',
            'id="advancementEvidence"', 'id="submitAdvancementProposal"',
            'id="advancementReviewId"', 'id="advancementReviewNote"',
            'id="approveAdvancement"', 'id="rejectAdvancement"',
            'id="advancementStatusAiId"', 'id="loadAdvancementStatus"',
            'id="advancementStatusResult"',
        ):
            self.assertIn(control, page)
        self.assertIn('request("/api/admin/advancement/reviews"', page)
        self.assertIn("evidence-review", page)

    def test_console_posts_only_to_existing_protected_routes(self):
        page = (ROOT / "owner-console.html").read_text()
        for path in (
            "/api/admin/coordination/work-orders",
            "/api/admin/coordination/coordinate",
            "/api/admin/coordination/route",
            "/api/admin/coordination/packages",
            "/api/admin/coordination/assignments",
            "/api/admin/coordination/scale-request",
        ):
            self.assertIn('data-post="' + path + '"', page)

    def test_app_does_not_cache_private_admin_responses(self):
        page = (ROOT / "owner-console.html").read_text()
        self.assertIn('cache:"no-store"', page)
        self.assertIn('credentials:"same-origin"', page)

    def test_icon_is_svg(self):
        icon = (ROOT / "owner-app-icon.svg").read_text()
        self.assertIn("<svg", icon)
        self.assertIn("</svg>", icon)


if __name__ == "__main__":
    unittest.main()
