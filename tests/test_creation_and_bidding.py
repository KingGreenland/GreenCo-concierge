import unittest
from game_creation import GameRequestError, create_game_plan, generate_html5_prototype
from bidding_engine import BiddingRequestError, create_bidding_plan, evaluate_bids


class GameCreationTests(unittest.TestCase):
    def test_creates_cross_platform_plan_without_claiming_execution(self):
        plan = create_game_plan({"concept": "A cooperative moon base survival game", "platform": "cross_platform"})
        self.assertEqual(plan["kind"], "game_creation_plan")
        self.assertEqual(plan["status"], "planning_only")
        self.assertTrue(plan["capabilities"]["plan_generation"])
        self.assertFalse(plan["capabilities"]["source_code_generation"])
        self.assertIn("Platform compatibility matrix", plan["deliverables"])

    def test_generates_playable_html5_starter_without_claiming_full_ai_generation(self):
        starter = generate_html5_prototype({"concept": "A cooperative moon base survival game"})
        self.assertEqual(starter["language"], "HTML5")
        self.assertIn("<canvas", starter["source"])
        self.assertIn("requestAnimationFrame", starter["source"])
        self.assertIn("WASD", starter["source"])
        with self.assertRaises(GameRequestError):
            generate_html5_prototype({"concept": "A cooperative moon base survival game", "platform": "ios"})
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

    def test_weighted_bid_evaluation_ranks_without_authorizing_award(self):
        result = evaluate_bids({"bids": [
            {"id": "vendor-a", "price": 100, "quality": 90, "delivery": 80},
            {"id": "vendor-b", "price": 120, "quality": 70, "delivery": 70}
        ]})
        self.assertEqual(result["ranked_bids"][0]["bid_id"], "vendor-a")
        self.assertFalse(result["award_authorized"])
        self.assertEqual(result["status"], "advisory_ranking_only")

    def test_bid_evaluation_rejects_duplicate_ids_and_invalid_weights(self):
        with self.assertRaises(BiddingRequestError):
            evaluate_bids({"bids": [{"id": "same", "price": 10}, {"id": "same", "price": 12}]})
        with self.assertRaises(BiddingRequestError):
            evaluate_bids({"bids": [{"id": "one", "price": 10}], "weights": {"price": -1}})
    def test_rejects_timezone_free_deadline(self):
        with self.assertRaises(BiddingRequestError):
            create_bidding_plan({"title": "Tender", "description": "Supply equipment to the project", "close_at": "2030-01-01T12:00:00"})


import json
import threading
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
import app


class CreationAndBiddingRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_game_creator_and_bidding_pages_are_served(self):
        for route, expected in (("/game-creator", "Game Creator"), ("/advanced-bidding", "Advanced Bidding")):
            with urlopen(self.base_url + route, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(expected.encode(), response.read())


    def test_game_and_bidding_plan_apis_return_structured_plans(self):
        cases = [
            ("/api/games/plan", {"concept": "A cooperative moon base survival game"}, "game_creation_plan"),
            ("/api/games/plan", {"concept": "A Windows strategy game about rebuilding cities", "platform": "windows"}, "game_creation_plan"),
            ("/api/bidding/plan", {"title": "Steel supply tender", "description": "Supply recycled steel for a new facility"}, "bidding_event_plan"),
        ]
        for route, payload, kind in cases:
            request = Request(
                self.base_url + route,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=3) as response:
                data = json.loads(response.read())
                self.assertEqual(response.status, 200)
                self.assertEqual(data["kind"], kind)
                self.assertEqual(data["status"], "planning_only")
                if kind == "game_creation_plan" and data["target_platform"] in {"web", "cross_platform"}:
                    self.assertIn("<canvas", data["starter_project"]["source"])
                if kind == "game_creation_plan" and data["target_platform"] == "windows":
                    self.assertIsNone(data["starter_project"])
                    self.assertIn("platform-specific", data["starter_project_note"])

    def test_status_exposes_planning_but_not_live_execution(self):
        with urlopen(self.base_url + "/api/status", timeout=3) as response:
            data = json.loads(response.read())
        caps = data["capabilities"]
        self.assertTrue(caps["game_creation_planning"])
        self.assertTrue(caps["game_starter_template_generation"])
        self.assertFalse(caps["game_source_code_generation"])
        self.assertTrue(caps["bidding_event_planning"])
        self.assertTrue(caps["advisory_bid_evaluation"])
        self.assertFalse(caps["live_bid_collection"])


if ( __name__ == "__main__"):
    unittest.main()


if __name__ == "__main__":
    unittest.main()
