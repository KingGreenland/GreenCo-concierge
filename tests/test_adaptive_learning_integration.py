import unittest

from adaptive_learning import classify_social_intent


class ConciergeAdaptiveIntegrationContractTests(unittest.TestCase):
    def test_concierge_addressed_social_request_is_classified(self):
        result = classify_social_intent("Help me find a friend", addressed_to_concierge=True)
        self.assertEqual(result["intent"], "find_people")
        self.assertEqual(result["action"], "prepare_authorized_workspace")

    def test_conversation_not_addressed_to_concierge_never_routes_action(self):
        result = classify_social_intent("Go get a shower", addressed_to_concierge=False)
        self.assertEqual(result["intent"], "not_addressed_to_concierge")
        self.assertEqual(result["action"], "none")

    def test_ordinary_statement_is_not_treated_as_social_command(self):
        result = classify_social_intent("People are talking about science today")
        self.assertEqual(result["intent"], "conversation_or_unknown")
        self.assertEqual(result["action"], "none")


if __name__ == "__main__":
    unittest.main()
