import unittest
from game_creation import GameRequestError, create_game_plan, generate_html5_prototype
from bidding_engine import BiddingRequestError, create_bidding_plan, evaluate_bids
from game_platforms import PlatformRequestError, create_market_quote, list_platforms
from game_release import COMMON_RELEASE_GATES, PLATFORM_GATES, GameReleaseError, evaluate_release_readiness, calculate_greenmail_commission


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
    def test_platform_catalog_covers_pc_mobile_consoles_and_vr(self):
        catalog = list_platforms()
        ids = {item['id'] for item in catalog['platforms']}
        self.assertTrue({'windows_pc_steam', 'ios_ipados', 'android_google_play', 'xbox_series', 'playstation5', 'nintendo_switch2', 'meta_quest'}.issubset(ids))
        self.assertEqual(next(item for item in catalog['platforms'] if item['id'] == 'web_html5')['adapter_status'], 'available_html5_starter')

    def test_market_quote_prices_production_and_multi_platform_adaptation(self):
        quote = create_market_quote({'platforms':['web_html5','windows_pc_steam','playstation5'], 'production_tier':'small_2d', 'port_tier':'simple_2d'})
        self.assertEqual(quote['platform_porting_budget']['selected_platform_count'], 3)
        self.assertEqual(quote['platform_porting_budget']['market_low_usd'], 16600)
        self.assertEqual(quote['platform_porting_budget']['market_high_usd'], 80000)
        self.assertEqual(sum(item['market_adaptation_low_usd'] for item in quote['selected_platforms']), 16600)
        self.assertEqual(sum(item['market_adaptation_high_usd'] for item in quote['selected_platforms']), 80000)
        self.assertFalse(quote['commercial_policy']['automatic_charge'])
        self.assertFalse(quote['brand_and_trademark_policy']['platform_logos_or_trade_dress_included'])
        self.assertIn(100, [fee['amount_usd'] for fee in quote['published_third_party_fees']])
        complex_quote = create_market_quote({'platforms':['playstation5'], 'production_tier':'high_end_3d', 'port_tier':'complex_custom'})
        self.assertTrue(complex_quote['production_budget']['market_high_is_open_ended'])
        self.assertTrue(complex_quote['platform_porting_budget']['market_high_is_open_ended'])
        wiiu = next(item for item in list_platforms()['platforms'] if item['id'] == 'nintendo_wii_u')
        self.assertEqual(wiiu['adapter_status'], 'legacy_no_new_release_path')

    def test_market_quote_rejects_unhashable_alias_and_budget_categories(self):
        for payload in (
            {"platform": []},
            {"platforms": ["web_html5"], "production_tier": []},
            {"platforms": ["web_html5"], "port_tier": {}},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(PlatformRequestError):
                    create_market_quote(payload)

    def test_market_quote_rejects_unknown_platform(self):
        with self.assertRaises(PlatformRequestError):
            create_market_quote({'platforms':['invented_console']})
    def test_generated_html5_prototype_escapes_script_closing_in_user_concept(self):
        payload = {"concept": "</script><script>alert(1)</script> a safe game"}
        starter = generate_html5_prototype(payload)
        self.assertNotIn("</script><script>alert(1)</script>", starter["source"])
        self.assertIn("\\u003c/script\\u003e", starter["source"])

    def test_game_brief_rejects_control_characters(self):
        with self.assertRaises(GameRequestError):
            create_game_plan({"concept": "A valid game idea with hidden\x00control"})
    def test_rejects_short_brief_and_invalid_platform(self):
        with self.assertRaises(GameRequestError):
            create_game_plan({"concept": "tiny"})
        with self.assertRaises(GameRequestError):
            create_game_plan({"concept": "A sufficiently detailed game idea", "platform": "unknown-os"})


class GameReleaseAndRevenueTests(unittest.TestCase):
    def test_ps5_release_stays_blocked_until_all_platform_and_common_gates_pass(self):
        evidence = {gate: True for gate in COMMON_RELEASE_GATES}
        evidence.update({gate: True for gate in PLATFORM_GATES['playstation5']})
        evidence['platform_build_verified'] = True
        evidence['platform_publishing_approval'] = True
        evidence['sony_platform_certification_passed'] = False
        result = evaluate_release_readiness({'platforms':['playstation5'], 'evidence':evidence})
        self.assertEqual(result['status'], 'blocked')
        self.assertIn('sony_platform_certification_passed', result['missing_gates'])
        self.assertFalse(result['publishing_authorized'])
        evidence['sony_platform_certification_passed'] = True
        result = evaluate_release_readiness({'platforms':['playstation5'], 'evidence':evidence})
        self.assertEqual(result['status'], 'evidence_complete_pending_independent_verification')
        self.assertTrue(result['independent_verification_required'])
        self.assertFalse(result['payment_collection_authorized'])

    def test_release_readiness_rejects_unknown_platform(self):
        with self.assertRaises(GameReleaseError):
            evaluate_release_readiness({'platforms':['not_a_real_platform'], 'evidence':{}})

    def test_greenmail_commission_preview_uses_five_percent_of_settled_net(self):
        result = calculate_greenmail_commission({'settlement_confirmed':True, 'gross_sales':'10000', 'sales_tax':'700', 'refunds':'200', 'platform_store_fees':'300', 'payment_processing_fees':'100', 'currency':'USD'})
        self.assertEqual(result['settled_net_receipts'], '9100.00')
        self.assertEqual(result['greenco_commission'], '455.00')
        self.assertEqual(result['creator_net_before_other_contractual_adjustments'], '8645.00')
        self.assertFalse(result['automatic_collection'])
        self.assertFalse(result['automatic_payout'])

    def test_commission_preview_does_not_deduct_processor_fees_and_uses_currency_precision(self):
        usd = calculate_greenmail_commission({
            "settlement_confirmed": True, "gross_sales": "100", "sales_tax": "5",
            "refunds": "0", "platform_store_fees": "10",
            "payment_processing_fees": "2", "currency": "USD",
        })
        self.assertEqual(usd["commissionable_settled_receipts"], "95.00")
        self.assertEqual(usd["greenco_commission"], "4.75")
        self.assertEqual(usd["fees_disclosed_separately"]["payment_processing_fees"], "2.00")
        jpy = calculate_greenmail_commission({
            "settlement_confirmed": True, "gross_sales": "1000", "sales_tax": "0",
            "refunds": "0", "currency": "JPY", "currency_exponent": 0,
        })
        self.assertEqual(jpy["greenco_commission"], "50")
        kwd = calculate_greenmail_commission({
            "settlement_confirmed": True, "gross_sales": "10.000", "sales_tax": "0",
            "refunds": "0", "currency": "KWD", "currency_exponent": 3,
        })
        self.assertEqual(kwd["greenco_commission"], "0.500")

    def test_commission_preview_deducts_final_chargebacks_but_not_platform_fees(self):
        result = calculate_greenmail_commission({
            "settlement_confirmed": True, "gross_sales": "100.00",
            "sales_tax": "5.00", "refunds": "0.00", "final_chargebacks": "10.00",
            "platform_store_fees": "25.00", "payment_processing_fees": "4.00",
            "currency": "USD", "currency_exponent": 2,
        })
        self.assertEqual(result["commissionable_settled_receipts"], "85.00")
        self.assertEqual(result["greenco_commission"], "4.25")
        self.assertEqual(result["fees_disclosed_separately"]["platform_store_fees"], "25.00")

    def test_commission_preview_rejects_oversized_amount_precision(self):
        with self.assertRaises(GameReleaseError):
            calculate_greenmail_commission({
                "settlement_confirmed": True,
                "gross_sales": "9" * 100,
            })

    def test_commission_preview_rejects_invalid_currency_code(self):
        with self.assertRaises(GameReleaseError):
            calculate_greenmail_commission({
                "settlement_confirmed": True, "gross_sales": "100", "currency": ["USD"],
            })

    def test_commission_preview_rejects_invalid_currency_exponent(self):
        with self.assertRaises(GameReleaseError):
            calculate_greenmail_commission({
                "settlement_confirmed": True, "gross_sales": "100",
                "currency_exponent": 19,
            })

    def test_commission_preview_requires_settlement_and_rejects_invalid_deductions(self):
        with self.assertRaises(GameReleaseError):
            calculate_greenmail_commission({'gross_sales':'100', 'settlement_confirmed':False})
        with self.assertRaises(GameReleaseError):
            calculate_greenmail_commission({'gross_sales':'100', 'sales_tax':'110', 'settlement_confirmed':True})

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
    def test_bidding_plan_rejects_hidden_control_characters(self):
        with self.assertRaises(BiddingRequestError):
            create_bidding_plan({
                "title": "Tender\\x00hidden",
                "description": "Supply equipment to the project",
            })

    def test_bid_evaluation_rejects_extreme_integer_values_without_overflow(self):
        huge = 10 ** 1000
        with self.assertRaises(BiddingRequestError):
            evaluate_bids({"bids": [{"id": "huge-price", "price": huge}]})
        with self.assertRaises(BiddingRequestError):
            evaluate_bids({"bids": [{"id": "huge-score", "price": 10, "quality": huge}]})

    def test_bid_evaluation_rejects_extreme_integer_weights_without_overflow(self):
        with self.assertRaises(BiddingRequestError):
            evaluate_bids({
                "bids": [{"id": "bid-a", "price": 10}],
                "weights": {"price": 10 ** 1000},
            })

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
    def test_platform_catalog_endpoint_is_served(self):
        with urlopen(self.base_url + "/api/games/platforms", timeout=3) as response:
            data = json.loads(response.read())
        self.assertEqual(data["kind"], "game_platform_catalog")
        self.assertTrue(any(item["id"] == "playstation5" for item in data["platforms"]))


    def test_game_and_bidding_plan_apis_return_structured_plans(self):
        cases = [
            ("/api/games/plan", {"concept": "A cooperative moon base survival game"}, "game_creation_plan"),
            ("/api/games/plan", {"concept": "A Windows strategy game about rebuilding cities", "platform": "windows"}, "game_creation_plan"),
            ("/api/games/plan", {"concept": "A cross-platform adventure for consoles and phones", "platforms": ["web_html5", "xbox_series", "ios_ipados"]}, "game_creation_plan"),
            ("/api/games/quote", {"platforms": ["web_html5", "windows_pc_steam"], "production_tier": "small_2d", "port_tier": "simple_2d"}, "game_market_quote"),
            ("/api/games/release-check", {"platforms": ["playstation5"], "evidence": {}}, "game_release_readiness"),
            ("/api/games/revenue-preview", {"settlement_confirmed": True, "gross_sales": "100", "sales_tax": "5", "refunds": "0", "platform_store_fees": "10", "payment_processing_fees": "2"}, "game_sale_commission_preview"),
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
                if kind == "game_market_quote":
                    self.assertEqual(data["status"], "indicative_estimate_only")
                    self.assertFalse(data["commercial_policy"]["automatic_charge"])
                    continue
                if kind == "game_release_readiness":
                    self.assertEqual(data["status"], "blocked")
                    self.assertFalse(data["publishing_authorized"])
                    continue
                if kind == "game_sale_commission_preview":
                    self.assertEqual(data["greenco_commission"], "4.75")
                    self.assertFalse(data["automatic_collection"])
                    continue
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
        self.assertTrue(caps["game_platform_catalog"])
        self.assertTrue(caps["market_based_game_estimates"])
        self.assertTrue(caps["game_release_readiness_checks"])
        self.assertTrue(caps["game_commission_preview"])
        self.assertFalse(caps["game_marketplace_sales"])
        self.assertFalse(caps["game_commission_collection"])
        self.assertFalse(caps["native_platform_builds"])
        self.assertFalse(caps["platform_brand_assets_licensed"])
        self.assertFalse(caps["game_source_code_generation"])
        self.assertTrue(caps["bidding_event_planning"])
        self.assertTrue(caps["advisory_bid_evaluation"])
        self.assertFalse(caps["live_bid_collection"])


if ( __name__ == "__main__"):
    unittest.main()


if __name__ == "__main__":
    unittest.main()
