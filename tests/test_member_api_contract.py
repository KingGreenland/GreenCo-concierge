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

    def test_member_registration_and_profile_are_linked_to_commercial_identity(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("member_commercial.ensure_member(member_id)", app)
        self.assertIn('"commercial": commercial', app)
        self.assertIn('"licenses": member_commercial.list_licenses(member_id)', app)
        self.assertIn('"billing_events": member_commercial.list_commercial_events(member_id)', app)

    def test_license_administration_is_owner_only_and_approval_bound(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"/api/admin/members/', app)
        self.assertIn('"identity_events": member_identity.list_events(target_member)', app)
        self.assertIn("if not self.authorized():", app)
        self.assertIn("if not self.same_origin_request():", app)
        self.assertIn("member_commercial.grant_license(", app)
        self.assertIn("member_commercial.change_license_status(", app)


    def test_external_access_grants_are_member_scoped_and_revocable(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        boundary = (ROOT / "access_boundary.py").read_text(encoding="utf-8")
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        self.assertIn('if path == "/api/member/access-grants":', app)
        self.assertIn('access_boundary.list_grants(member_id)', app)
        self.assertIn('access_boundary.create_grant(member_id, payload)', app)
        self.assertIn('access_boundary.revoke_grant(member_id, access_revoke_match.group(1))', app)
        self.assertIn('WHERE member_id=%s::uuid AND grant_id=%s::uuid', boundary)
        self.assertIn('expires_at>NOW()', boundary)
        self.assertIn('id="external-access"', page)
        self.assertIn('id="access-grant-request"', page)
        self.assertIn('id="access-grants-list"', page)
        self.assertIn('Revoke access', page)
        self.assertIn('confirmed:data.get("confirmed")==="on"', page)

    def test_external_email_requires_member_scoped_recipient_grant(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        email = (ROOT / "email_service.py").read_text(encoding="utf-8")
        route = app.split('if path == "/api/email/send":', 1)[1].split('if path == "/api/creator/learning/observe":', 1)[0]
        self.assertIn('member_id = self.member_id()', route)
        self.assertIn('access_grant_id=payload.get("access_grant_id")', route)
        self.assertIn('member_confirmed=payload.get("member_confirmed") is True', route)
        self.assertIn('authorize_access(member_id, access_grant_id, "email_account", draft["to"], "send")', email)

    def test_member_creation_and_communications_are_attributed_to_signed_user(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("member_commercial.associate_creation(", app)
        self.assertIn("member_commercial.associate_communication(", app)
        self.assertIn('has_permission(member_id, "workspace.write")', app)
        self.assertIn('has_permission(member_id, "workspace.read")', app)
        self.assertIn('has_permission(member_id, "business.matrix.create")', app)
        self.assertIn('has_permission(member_id, "business.matrix.read")', app)
        self.assertIn('has_permission(member_id, "business.matrix.create")', app)
        self.assertIn("business_tenants.update_settings(member_id, business_matrix_match.group(1), payload)", app)
        self.assertIn('has_permission(member_id, "communications.read")', app)
        self.assertIn('has_permission(member_id, "communications.send")', app)
        self.assertIn('has_permission(member_id, "communications.manage")', app)

    def test_creator_routes_require_signed_member_and_license(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        creator = app.split('if path in ("/api/creator/plan", "/api/creator/model"):', 1)[1]
        creator = creator.split("inbound_federation_match =", 1)[0]
        self.assertIn("if not member_id:", creator)
        self.assertIn('member_commercial.has_permission(member_id, required_permission)', creator)
        self.assertIn('member_identity.record_event(member_id, "activity.denied"', creator)
        self.assertIn('member_identity.record_event(member_id, "activity.authorized"', creator)

    def test_owner_portal_has_member_license_and_commercial_controls(self):
        admin = (ROOT / "admin.html").read_text(encoding="utf-8")
        self.assertIn('id="memberPanel"', admin)
        self.assertIn('id="memberLicenseForm"', admin)
        self.assertIn('id="memberIdentityEvents"', admin)
        self.assertIn("data.identity_events", admin)
        self.assertIn("/api/admin/members/", admin)
        self.assertIn("Signed agreement document reference", admin)

    def test_member_billing_panel_formats_currency_minor_units(self):
        page = (ROOT / "member.html").read_text(encoding="utf-8")
        self.assertIn("function formatMinor(amount,currency)", page)
        self.assertIn("resolvedOptions().maximumFractionDigits", page)
        self.assertIn("formatMinor(item.gross_amount_minor,item.currency)", page)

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
