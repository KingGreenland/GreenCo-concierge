import unittest

from human_connection_flow import is_connection_request, resolve_connection_flow


class HumanConnectionFlowTests(unittest.TestCase):
    def test_recognizes_explicit_request_without_labeling_user(self):
        self.assertTrue(is_connection_request("I'd like to make some friends"))
        result = resolve_connection_flow("I'd like to make some friends")
        self.assertEqual(result["status"], "connection_offer")
        self.assertIn("Would you prefer", result["message"])
        self.assertNotIn("diagnos", result["message"].lower())

    def test_asks_location_as_optional_user_guided_choice(self):
        conversation = [
            {"role": "user", "content": "I'd like to make some friends"},
            {"role": "assistant", "content": "Would you prefer a friendly conversation, people with shared interests, or people to collaborate with?"},
            {"role": "user", "content": "People with shared interests"},
        ]
        result = resolve_connection_flow("People with shared interests", conversation)
        self.assertEqual(result["status"], "connection_preference")
        self.assertIn("exact address", result["message"])
        self.assertIn("online", result["location_options"])

    def test_online_choice_never_claims_a_match_or_contacts_members(self):
        conversation = [
            {"role": "user", "content": "I'd like to make some friends"},
            {"role": "assistant", "content": "Would you prefer a friendly conversation, people with shared interests, or people to collaborate with?"},
            {"role": "user", "content": "People with shared interests"},
            {"role": "assistant", "content": "Should I keep suggestions online, focus on a place or region you choose, or include both?"},
        ]
        result = resolve_connection_flow("Online only", conversation)
        self.assertEqual(result["status"], "connection_directory_unavailable")
        self.assertEqual(result["connection_preferences"]["location_scope"], "online")
        self.assertFalse(result["connection_preferences"]["member_contacted"])
        self.assertFalse(result["connection_preferences"]["match_claimed"])
        self.assertEqual(result["actions"][0]["path"], "/")

    def test_local_choice_is_user_directed_and_no_exact_location_is_requested(self):
        conversation = [
            {"role": "user", "content": "I want someone to talk to"},
            {"role": "assistant", "content": "Would you prefer a friendly conversation, people with shared interests, or people to collaborate with?"},
            {"role": "user", "content": "Friendly conversation"},
            {"role": "assistant", "content": "Should I keep suggestions online, focus on a place or region you choose, or include both?"},
        ]
        result = resolve_connection_flow("Local / nearby", conversation)
        self.assertEqual(result["connection_preferences"]["location_scope"], "local")
        self.assertFalse(result["connection_preferences"]["exact_location_requested"])

    def test_does_not_infer_connection_request_from_unrelated_text(self):
        self.assertFalse(is_connection_request("Help me write a program"))

    def test_rejects_oversized_message(self):
        with self.assertRaises(ValueError):
            resolve_connection_flow("x" * 1201)


if __name__ == "__main__":
    unittest.main()
