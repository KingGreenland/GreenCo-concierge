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



    def test_enum_preferences_reject_non_string_and_unhashable_values(self):
        for invalid in (None, 1, True, [], {}, ["warm"]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    evolution.validate_preferences({
                        "conversation": {"tone": invalid},
                    })

if __name__ == "__main__":
    unittest.main()
