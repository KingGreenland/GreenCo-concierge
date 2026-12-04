import unittest
import concierge_evolution as evolution


class ConciergeEvolutionTests(unittest.TestCase):
    def test_feedback_requires_member_confirmation(self):
        with self.assertRaises(PermissionError):
            evolution.create_evolution_proposal({}, {"conversation": {"tone": "warm"}}, member_confirmed=False)

    def test_proposal_does_not_apply_automatically(self):
        proposal = evolution.create_evolution_proposal(
            {"conversation": {"tone": "direct"}},
            {"conversation": {"detail_level": "detailed"}, "interests": {"topics": ["robotics"]}},
            member_confirmed=True,
        )
        self.assertEqual(proposal["status"], "awaiting_member_approval")
        self.assertFalse(proposal["applies_automatically"])
        self.assertEqual(proposal["proposed_preferences"]["conversation"]["tone"], "direct")

    def test_approval_versions_and_preserves_rollback(self):
        old = {"conversation": {"tone": "direct"}}
        proposal = evolution.create_evolution_proposal(old, {"conversation": {"tone": "warm"}}, member_confirmed=True)
        result = evolution.approve_evolution(old, proposal, member_approved=True, current_version=4)
        self.assertEqual(result["profile_version"], 5)
        self.assertEqual(result["previous_preferences"], old)
        self.assertTrue(result["rollback_available"])

    def test_personalization_master_switch_disables_all_preferences(self):
        prefs = {
            "conversation": {"tone": "warm"},
            "interests": {"topics": ["robotics"]},
            "personalization": {"enabled": False},
        }
        self.assertEqual(evolution.effective_preferences(prefs), {})

    def test_granular_switches_filter_only_the_selected_preference(self):
        prefs = {
            "conversation": {"tone": "warm", "detail_level": "detailed", "humor": "light"},
            "interests": {"topics": ["robotics"]},
            "personalization": {"tone_enabled": False, "interests_enabled": False},
        }
        effective = evolution.effective_preferences(prefs)
        self.assertEqual(effective["conversation"], {"detail_level": "detailed", "humor": "light"})
        self.assertNotIn("interests", effective)

    def test_evolution_suggestions_are_opt_in_by_default(self):
        settings = evolution.personalization_settings({})
        self.assertFalse(settings["evolution_suggestions_enabled"])
        self.assertTrue(settings["enabled"])

    def test_optional_features_are_disabled_by_default_and_core_workspaces_remain_on(self):
        settings = evolution.feature_settings({})
        self.assertTrue(settings["project_workspace_enabled"])
        self.assertTrue(settings["business_operations_enabled"])
        self.assertTrue(settings["file_uploads_enabled"])
        self.assertFalse(settings["ai_assistance_enabled"])
        self.assertFalse(settings["research_enabled"])
        self.assertFalse(settings["code_testing_enabled"])
        self.assertFalse(settings["emergency_profile_enabled"])

    def test_feature_switches_validate_and_preserve_unrelated_preferences(self):
        saved = evolution.validate_preferences({
            "features": {"project_workspace_enabled": False, "ai_assistance_enabled": True},
            "conversation": {"tone": "warm"},
        })
        self.assertFalse(evolution.feature_enabled(saved, "project_workspace_enabled"))
        self.assertFalse(evolution.feature_enabled(saved, "ai_assistance_enabled"))
        self.assertEqual(saved["conversation"]["tone"], "warm")
        with self.assertRaises(ValueError):
            evolution.validate_preferences({"features": {"research_enabled": "yes"}})
        with self.assertRaises(ValueError):
            evolution.feature_enabled({}, "payments_enabled")

    def test_feature_catalog_discloses_license_price_and_activation_status(self):
        catalog = evolution.feature_catalog()
        for feature in evolution.FEATURE_DEFAULTS:
            self.assertIn("license", catalog[feature])
            self.assertIn("price", catalog[feature])
            self.assertIn("billing", catalog[feature])
        self.assertIn("No standalone feature price is published", catalog["project_workspace_enabled"]["price"])
        self.assertFalse(catalog["ai_assistance_enabled"]["activation_available"])
        self.assertFalse(catalog["research_enabled"]["activation_available"])
        self.assertFalse(catalog["code_testing_enabled"]["activation_available"])

    def test_free_feature_reactivation_requires_explicit_license_acceptance(self):
        current = {"features": {"project_workspace_enabled": False}}
        requested = {"features": {"project_workspace_enabled": True}}
        self.assertTrue(evolution.feature_activation_errors(current, requested))
        accepted = {
            "features": {"project_workspace_enabled": True},
            "feature_licenses": {"project_workspace_accepted": True},
        }
        self.assertEqual(evolution.feature_activation_errors(current, accepted), [])

    def test_accepted_feature_license_cannot_be_withdrawn_while_feature_stays_on(self):
        current = {
            "features": {"project_workspace_enabled": True},
            "feature_licenses": {"project_workspace_accepted": True},
        }
        revoke_only = {
            "features": {"project_workspace_enabled": True},
            "feature_licenses": {"project_workspace_accepted": False},
        }
        self.assertTrue(evolution.feature_activation_errors(current, revoke_only))
        disable_and_revoke = {
            "features": {"project_workspace_enabled": False},
            "feature_licenses": {"project_workspace_accepted": False},
        }
        self.assertEqual(evolution.feature_activation_errors(current, disable_and_revoke), [])

    def test_paid_feature_activation_is_blocked_until_license_and_price_are_ready(self):
        current = {}
        requested = {
            "features": {"ai_assistance_enabled": True},
            "feature_licenses": {},
        }
        errors = evolution.feature_activation_errors(current, requested)
        self.assertTrue(errors)
        self.assertIn("Pricing", errors[0])
        self.assertFalse(evolution.feature_enabled(
            {"features": {"ai_assistance_enabled": True}}, "ai_assistance_enabled"
        ))

    def test_feature_license_acceptance_must_be_boolean(self):
        with self.assertRaises(ValueError):
            evolution.validate_preferences({
                "feature_licenses": {"project_workspace_accepted": "yes"}
            })

    def test_personalization_switches_must_be_boolean(self):
        with self.assertRaises(ValueError):
            evolution.validate_preferences({"personalization": {"enabled": "yes"}})

    def test_evolution_cannot_change_personalization_or_consent_switches(self):
        with self.assertRaises(ValueError):
            evolution.create_evolution_proposal(
                {},
                {"personalization": {"enabled": False}},
                member_confirmed=True,
            )

    def test_rollback_requires_approval(self):
        with self.assertRaises(PermissionError):
            evolution.rollback_evolution({}, member_approved=False)

    def test_sensitive_or_unknown_preference_fields_rejected(self):
        with self.assertRaises(ValueError):
            evolution.validate_preferences({"conversation": {"political_affiliation": "x"}})


if __name__ == "__main__":
    unittest.main()
