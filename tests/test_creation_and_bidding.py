import unittest
from game_creation import GameRequestError, create_game_plan
from bidding_engine import BiddingRequestError, create_bidding_plan


class GameCreationTests(unittest.TestCase):
    def test_creates_cross_platform_plan_without_claiming_execution(self):
        plan = create_game_plan({"concept": "A cooperative moon base survival game", "platform": "cross_platform"})
        self.assertEqual(plan["kind"], "game_creation_plan")
        self.assertEqual(plan["status"], "planning_only")
        self.assertTrue(plan["capabilities"]["plan_generation"])
        self.assertFalse(plan["capabilities"]["source_code_generation"])
        self.assertIn("Platform compatibility matrix", plan["deliverables"])

    def test_rejects_short_brief_and_invalid_platform(self):
        with self.assertRaises(GameRequestError):
            create_game_plan({"concept": "tiny"})
        with self.assertRaises(GameRequestError):
            create_game_plan({"concept": "A sufficiently detailed game idea", "platform": "unknown-os"})


class BiddingPlanTests(unittest.TestCase):
    def test_creates_sealed_bid_plan_with_audit_controls(self):
        plan = create_bidding_plan({"title": "Steel supply tender", "description": "Supply recycled steel for a new facility"})
        self.assertEqual(plan["method"], "sealed_bid")
        self.assertTrue(plan["capabilities"]["event_plan_generation"])
        self.assertFalse(plan["capabilities"]["live_bid_collection"])
        self.assertTrue(any("sealed" in item.lower() for item in plan["fairness_controls"]))

    def test_rejects_bad_method_currency_and_past_deadline(self):
        base = {"title": "Tender", "description": "Supply equipment to the project"}
        with self.assertRaises(BiddingRequestError):
            create_bidding_plan({**base, "method": "secret"})
        with self.assertRaises(BiddingRequestError):
            create_bidding_plan({**base, "currency": "US"})
        with self.assertRaises(BiddingRequestError):
            create_bidding_plan({**base, "close_at": "2020-01-01T00:00:00Z"})

    def test_rejects_timezone_free_deadline(self):
        with self.assertRaises(BiddingRequestError):
            create_bidding_plan({"title": "Tender", "description": "Supply equipment to the project", "close_at": "2030-01-01T12:00:00"})


if ( __name__ == "__main__"):
    unittest.main()
