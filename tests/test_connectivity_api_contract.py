import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class ConnectivityApiContractTests(unittest.TestCase):
    def test_authenticated_connectivity_suggestion_route_is_wired(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"/api/member/connectivity/suggestions"', app)
        self.assertIn("connectivity_suggestions.build_connectivity_recommendations(", app)
        self.assertIn('self.member_json_response(200, {"recommendations": generated, "proposal": proposal})', app)

    def test_member_ui_requires_opt_in_and_explicit_proposal_approval(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        self.assertIn('name="connectivity_suggestions_enabled"', page)
        self.assertIn('api("/api/member/connectivity/suggestions","POST"', page)
        self.assertIn('api("/api/member/evolution/approve","POST",{proposal_id:d.proposal.proposal_id})', page)
        self.assertIn("does not scan for or join networks", page)


if __name__ == "__main__":
    unittest.main()
