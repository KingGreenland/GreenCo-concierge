import unittest
from concierge_navigation import ConciergeCommandError, resolve_command


class ConciergeNavigationTests(unittest.TestCase):
    def test_food_intent_asks_one_natural_choice(self):
        result = resolve_command("I'm hungry")
        self.assertEqual(result["status"], "clarification")
        self.assertEqual(result["question_count"], 1)
        self.assertIn("recipe", result["message"])
        self.assertEqual(result["actions"], [])

    def test_program_request_routes_to_program_studio_without_questions(self):
        result = resolve_command("Help me build an app")
        self.assertEqual(result["status"], "navigate")
        self.assertEqual(result["question_count"], 0)
        self.assertEqual(result["actions"][0]["path"], "/programs")

    def test_product_and_market_routes(self):
        self.assertEqual(resolve_command("I want to shop")["actions"][0]["path"], "/products")
        self.assertEqual(resolve_command("Show funding options")["actions"][0]["path"], "/funding")

    def test_business_development_fails_closed(self):
        result = resolve_command("I want to start a business")
        self.assertEqual(result["status"], "restricted")
        self.assertEqual(result["actions"], [])


    def test_all_integrated_workspaces_have_direct_navigation(self):
        cases = {
            "open Creator Studio": "/creator-studio",
            "find a supplier": "/vendor-network",
            "open creator network": "/vendor-network",
            "open my account": "/member",
            "open email studio": "/email",
            "open emergency help": "/emergency-call",
            "manage extensions": "/extensions",
            "open business operations": "/business-operations",
            "review a bid": "/advanced-bidding",
            "create a game": "/game-creator",
        }
        for message, expected_path in cases.items():
            with self.subTest(message=message):
                result = resolve_command(message)
                self.assertEqual(result["status"], "navigate")
                self.assertEqual(result["actions"][0]["path"], expected_path)

    def test_context_is_bounded_and_used_for_followup(self):
        result = resolve_command("and make an app", conversation=[
            {"role": "user", "content": "I need software for inventory"},
            {"role": "assistant", "content": "I can help with that."},
        ])
        self.assertEqual(result["status"], "navigate")
        self.assertTrue(result["context_used"])

    def test_unknown_intent_asks_at_most_one_question(self):
        result = resolve_command("Can you help?")
        self.assertEqual(result["question_count"], 1)

    def test_rejects_empty_or_oversized_input(self):
        with self.assertRaises(ConciergeCommandError):
            resolve_command(" ")
        with self.assertRaises(ConciergeCommandError):
            resolve_command("x" * 1201)

    def test_client_supplied_membership_does_not_grant_tier2(self):
        result = resolve_command("business development", permitted_areas=["tier2"])
        self.assertEqual(result["status"], "restricted")


if __name__ == "__main__":
    unittest.main()
