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

    def test_feature_settings_menu_exposes_member_controls_and_locked_platform_gates(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        for field in ("project_workspace_enabled", "business_operations_enabled",
                      "file_uploads_enabled", "ai_assistance_enabled",
                      "research_enabled", "code_testing_enabled",
                      "emergency_profile_enabled"):
            self.assertIn('name="' + field + '"', page)
        self.assertIn('id="feature-settings"', page)
        self.assertIn("Payment processing and automatic payouts", page)
        self.assertIn("Autonomous live investing and trading", page)
        self.assertIn("Physical plant and machine control", page)
        self.assertIn("Automatic production deployment", page)
        self.assertIn("Plant Automation is OFF by default", page)
        for field in ("multi_link_enabled", "relay_discovery_enabled",
                      "relay_upload_opt_in", "allow_metered",
                      "boost_duration_seconds", "relay_upload_limit_mbps"):
            self.assertIn('name="' + field + '"', page)
        self.assertIn('id="connectivity-feature-settings"', page)
        self.assertIn("No native GreenCo voice runtime is connected", page)
        self.assertIn("Continuous/background learning", page)

    def test_feature_settings_display_licenses_costs_and_revenue_share_separately(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        for phrase in ("GreenCo Member Beta License v1", "GreenCo Business Workspace Beta License v1",
                       "GreenCo Project File Handling Beta License v1",
                       "not published; usage-based pricing is not configured",
                       "Activation locked until license, price and billing are ready",
                       "no upfront creation fee", "separate 5% participation"):
            self.assertIn(phrase, page)
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("feature_catalog", app)
        self.assertIn("feature_activation_errors", app)
        self.assertIn('"activation_errors"', app)

    def test_feature_catalog_has_server_side_license_and_price_gates(self):
        evolution = (ROOT / "concierge_evolution.py").read_text(encoding="utf-8")
        self.assertIn("FEATURE_CATALOG", evolution)
        self.assertIn("def feature_activation_errors(", evolution)
        self.assertIn("activation_available", evolution)
        self.assertIn("feature_licenses", evolution)

    def test_server_enforces_member_feature_settings(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        for feature in ("project_workspace_enabled", "business_operations_enabled",
                        "file_uploads_enabled", "ai_assistance_enabled",
                        "research_enabled", "code_testing_enabled",
                        "emergency_profile_enabled"):
            self.assertIn('"' + feature + '"', app)
        self.assertIn("def member_feature_enabled(", app)
        self.assertIn("Fail closed when the member record", app)

    def test_concierge_navigation_applies_only_effective_member_preferences(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("concierge_evolution.effective_preferences(", app)
        self.assertIn("member_profile_accessed = True", app)

    def test_member_setup_documents_settings_and_limitations(self):
        docs = (ROOT / "MEMBER_ACCOUNT_SETUP.md").read_text(encoding="utf-8")
        self.assertIn("master personalization switch", docs)
        self.assertIn("model-backed personality engine", docs)
        self.assertIn("MEMBER_DATA_ENCRYPTION_KEY", docs)

    def test_member_and_emergency_pages_are_not_overlaid(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"/emergency-call", "/member"', app)


if __name__ == "__main__":
    unittest.main()
