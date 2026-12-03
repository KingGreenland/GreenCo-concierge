import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class MemberApiContractTests(unittest.TestCase):
    def test_member_routes_use_server_resolved_session(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('def member_id(self):', app)
        self.assertIn('member_accounts.resolve_session(token)', app)
        self.assertIn('if path == "/api/member/me":', app)
        self.assertIn('if path == "/api/member/register":', app)
        self.assertIn('if path == "/api/member/login":', app)
        self.assertIn('if path == "/api/member/preferences" and self.command == "PUT":', app)

    def test_emergency_profile_and_account_deletion_are_member_scoped(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('member_accounts.save_emergency_profile(', app)
        self.assertIn('member_accounts.delete_emergency_profile(member_id)', app)
        self.assertIn('member_accounts.verify_member_password(member_id', app)
        self.assertIn('member_accounts.delete_account(member_id)', app)

    def test_member_page_has_a_valid_evolution_proposal_container(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        self.assertIn('<div id="proposal" aria-live="polite"></div>', page)
        self.assertNotIn('</form>div id="proposal"', page)


    def test_member_portal_exposes_accessibility_and_personality_controls(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        for field in ("humor", "format", "feedback_style", "topics", "active_goals",
                      "plain_language", "captions", "reduced_motion"):
            self.assertIn('name="' + field + '"', page)
        self.assertIn('el.type==="checkbox"', page)

    def test_personalization_settings_menu_has_independent_switches(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        for field in ("enabled", "conversation_enabled", "tone_enabled",
                      "detail_level_enabled", "humor_enabled", "format_enabled",
                      "interests_enabled", "goals_enabled", "work_style_enabled",
                      "planning_style_enabled", "initiative_enabled",
                      "feedback_style_enabled", "accessibility_enabled",
                      "plain_language_enabled", "captions_enabled",
                      "reduced_motion_enabled", "evolution_suggestions_enabled"):
            self.assertIn('name="' + field + '"', page)
        self.assertIn('id="personalization-settings"', page)
        self.assertIn('role="switch"', page)

    def test_concierge_navigation_applies_only_effective_member_preferences(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("concierge_evolution.effective_preferences(", app)
        self.assertIn("member_profile_accessed = True", app)

    def test_member_setup_documents_settings_and_limitations(self):
        docs = (ROOT / "MEMBER_ACCOUNT_SETUP.md").read_text(encoding="utf-8")
        self.assertIn("master personalization switch", docs)
        self.assertIn("not yet a model-backed personality engine", docs)
        self.assertIn("MEMBER_DATA_ENCRYPTION_KEY", docs)

    def test_member_and_emergency_pages_are_not_overlaid(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"/emergency-call", "/member"', app)


if __name__ == "__main__":
    unittest.main()
