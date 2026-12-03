import unittest

from adaptive_learning import (
    LearningCandidate, LearningConsent, evaluate_learning,
    classify_social_intent, build_social_match_constraints, governed_evolution_gate,
)


class AdaptiveLearningTests(unittest.TestCase):
    def test_personal_preference_requires_consent_and_explicit_signal(self):
        candidate = LearningCandidate("personal", "interests", "topic", "astronomy",
                                      "member_explicit_statement", 0.95, True)
        self.assertFalse(evaluate_learning(candidate, LearningConsent()).accepted)
        self.assertTrue(evaluate_learning(candidate, LearningConsent(personal_memory=True)).accepted)

    def test_no_learning_from_overheard_or_private_conversation(self):
        candidate = LearningCandidate("personal", "interests", "topic", "astronomy",
                                      "overheard_speech", 0.99, True)
        result = evaluate_learning(candidate, LearningConsent(personal_memory=True))
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "private_or_unaddressed_content_excluded")

    def test_sensitive_categories_never_enter_learning(self):
        candidate = LearningCandidate("personal", "health", "condition", "x",
                                      "member_explicit_statement", 1.0, True)
        self.assertEqual(evaluate_learning(candidate, LearningConsent(personal_memory=True)).reason,
                         "sensitive_data_excluded")

    def test_shared_learning_requires_opt_in_and_minimized_signal(self):
        candidate = LearningCandidate("shared", "device_intent_pattern", "intent", "alarm",
                                      "derived_non_content_signal", 0.8)
        self.assertFalse(evaluate_learning(candidate, LearningConsent()).accepted)
        self.assertTrue(evaluate_learning(candidate, LearningConsent(shared_improvement=True)).accepted)

    def test_system_code_changes_cannot_self_authorize(self):
        result = governed_evolution_gate(tests_passed=True, security_review_passed=True,
            privacy_review_passed=True, rollback_verified=True, owner_approved=False)
        self.assertFalse(result["eligible"])

    def test_permission_or_financial_changes_are_never_auto_released(self):
        result = governed_evolution_gate(tests_passed=True, security_review_passed=True,
            privacy_review_passed=True, rollback_verified=True, owner_approved=True,
            changes_permissions_or_finance=True)
        self.assertFalse(result["eligible"])

    def test_social_intent_routing(self):
        self.assertEqual(classify_social_intent("Help me find a friend")["intent"], "find_people")
        self.assertEqual(classify_social_intent("Help me find a friend", False)["action"], "none")

    def test_matching_requires_both_discovery_and_matching_opt_in(self):
        denied = build_social_match_constraints(discoverable=True, matching_opt_in=False,
            interests=["science"], skills=[], goals=[], communication_preferences=[])
        self.assertFalse(denied["enabled"])
        allowed = build_social_match_constraints(discoverable=True, matching_opt_in=True,
            interests=["science"], skills=["design"], goals=["build a project"],
            communication_preferences=["text"])
        self.assertTrue(allowed["enabled"])
        self.assertTrue(allowed["requires_mutual_consent_before_introduction"])


if __name__ == "__main__":
    unittest.main()
