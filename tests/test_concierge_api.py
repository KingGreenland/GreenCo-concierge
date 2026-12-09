import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app


class ConciergeApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, path, method="GET", payload=None):
        body = json.dumps(payload) if payload is not None else None
        with patch("app.rate_limited", return_value=False):
            conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
            conn.request(method, path, body=body, headers={"Content-Type": "application/json"} if payload is not None else {})
            response = conn.getresponse()
            result = response.read().decode("utf-8")
            status = response.status
            headers = dict(response.getheaders())
            conn.close()
        return status, result, headers

    def test_member_chat_matches_local_engine_consent_and_response_contract(self):
        page = (app.ROOT / "concierge-chat.html").read_text(encoding="utf-8")
        self.assertIn('id="public-data-consent"', page)
        self.assertNotIn('id="provider-consent"', page)
        self.assertNotIn('id="cost-consent"', page)
        self.assertIn('data_sensitivity:"public"', page)
        self.assertIn('typeof data.message==="string"?data.message', page)
        self.assertIn('content:assistantText', page)
        self.assertIn('history.slice(-8).map', page)
        self.assertIn('slice(0,400)', page)
        self.assertNotIn("provider_processing_approved:true", page)
        self.assertNotIn("model_usage_cost_approved:true", page)
        self.assertIn("does not call an external AI provider", page)

    def test_public_pages_embed_concierge(self):
        status, body, _ = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn('id="greenco-concierge-frame"', body)
        self.assertIn('src="/concierge-widget"', body)

    def test_widget_is_served(self):
        status, body, headers = self.request("/concierge-widget")
        self.assertEqual(status, 200)
        self.assertIn("GREENCO CLONE CONCIERGE", body)
        self.assertEqual(headers.get("X-Frame-Options"), "SAMEORIGIN")
        self.assertIn("frame-ancestors 'self'", headers.get("Content-Security-Policy", ""))

    def test_command_api_routes_without_clarification(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {"message": "Help me build an app"})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "navigate")
        self.assertEqual(result["actions"][0]["path"], "/programs")
        self.assertEqual(result["question_count"], 0)

    def test_command_api_connects_reasoning_engine_to_developer_knowledge(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {
            "message": "Help debug a Python API authentication failure",
            "conversation": [],
        })
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "reasoned")
        self.assertEqual(result["engine"], "greenco-reasoning-core/0.3.0")
        self.assertTrue(result["knowledge_sources"])
        self.assertIn("Relevant GreenCo developer references", result["message"])
        self.assertEqual(result["execution_performed"], False)
    def test_temporary_chat_round_trip_uses_local_engine_without_bearer_header(self):
        expected = {
            "status": "responded",
            "message": "Hello from the GreenCo local engine.",
            "master_control": {"status": "degraded"},
        }
        with (
            patch.object(app.Handler, "same_origin_request", return_value=True),
            patch.object(app.Handler, "secure_transport_request", return_value=True),
            patch.object(app.temporary_concierge_access, "authorized", return_value=True) as authorized,
            patch("greenco_conversation_ai.respond", return_value=expected) as respond,
            patch.object(app, "report_master_concierge_activity"),
        ):
            status, body, _ = self.request(
                "/api/temporary-concierge/chat", "POST",
                {"message": "hello GreenCo", "history": [], "session_id": "test-session"},
            )
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(result["message"], expected["message"])
        self.assertEqual(result["provider"], "greenco_local")
        self.assertEqual(result["external_model_calls"], 0)
        self.assertEqual(result["coordination"]["status"], "degraded")
        authorized.assert_called_once_with("")
        respond.assert_called_once()

    def test_temporary_chat_page_is_served_only_when_development_switch_is_enabled(self):
        with patch.object(app.temporary_concierge_access, "enabled", return_value=True):
            status, body, _ = self.request("/temporary-concierge")
        self.assertEqual(status, 200)
        self.assertIn("/api/temporary-concierge/chat", body)
        self.assertIn("GreenCo local engine", body)

    def test_member_chat_uses_greenCo_local_engine_and_survives_coordinator_failure(self):
        with (
            patch.object(app.Handler, "same_origin_request", return_value=True),
            patch.object(app.Handler, "member_id", return_value="member-test"),
            patch("app.member_accounts.initialize"),
            patch("app.concierge_coordination_ai.route_workload", side_effect=RuntimeError("coordinator unavailable")),
        ):
            status, body, _ = self.request(
                "/api/member/concierge/chat", "POST",
                {"message": "hello GreenCo", "history": []},
            )
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["provider"], "greenco_local")
        self.assertEqual(result["external_model_calls"], 0)
        self.assertEqual(result["understanding"]["intent"], "greeting")
        self.assertEqual(result["coordination"]["coordinator_assignment"]["status"], "degraded")
        self.assertTrue(result["coordination"]["master_remains_final_answer_authority"])

    def test_video_request_routes_to_separate_video_evolution_module(self):
        status, body, _ = self.request(
            "/api/concierge/command", "POST",
            {"message": "Create a 30 second commercial for a reusable water bottle"},
        )
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "production_plan_only")
        self.assertEqual(result["version"], "greenco.video-project.v1")
        self.assertEqual(result["project"]["format"], "commercial")
        self.assertFalse(result["production"]["rendering_enabled"])
        self.assertFalse(result["production"]["external_provider_called"])
        self.assertFalse(result["production"]["publishing_enabled"])

    def test_command_api_uses_one_clarification_for_ambiguous_food_request(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {"message": "I'm hungry"})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "clarification")
        self.assertEqual(result["question_count"], 1)

    def test_client_cannot_unlock_tier2(self):
        status, body, _ = self.request("/api/concierge/command", "POST", {
            "message": "Open business development", "permitted_areas": ["tier2"]
        })
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["status"], "restricted")
        self.assertEqual(result["actions"], [])


if __name__ == "__main__":
    unittest.main()
