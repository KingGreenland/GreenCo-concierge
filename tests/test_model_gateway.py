import io
import json
import os
import unittest
from decimal import Decimal
from unittest.mock import patch

import model_gateway
import specialist_agents


def config(**overrides):
    values = dict(
        enabled=True, provider_approved=True, spend_approved=True,
        provider_id="custom_json", model_id="approved-model",
        api_url="https://models.example.test/v1/complete", api_key="test-secret",
        allowed_hosts=("models.example.test",),
        daily_budget_micros=100_000_000, member_daily_budget_micros=20_000_000, max_request_micros=10_000_000,
        input_rate_micros_per_million=5_000_000,
        output_rate_micros_per_million=15_000_000,
        max_input_tokens=1000, max_output_tokens=500, timeout_seconds=10,
    )
    values.update(overrides)
    return model_gateway.GatewayConfig(**values)


class FakeResponse:
    status = 200
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, limit):
        return self.payload[:limit]


class FakeOpener:
    def __init__(self, response):
        self.response = response
        self.request = None
    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return self.response


class ModelGatewayTests(unittest.TestCase):
    def test_default_configuration_is_disabled(self):
        names = (
            "MODEL_GATEWAY_ENABLED", "MODEL_PROVIDER_APPROVED", "MODEL_SPEND_APPROVED",
            "MODEL_PROVIDER", "MODEL_ID", "MODEL_API_URL", "MODEL_API_KEY",
            "MODEL_ALLOWED_HOSTS", "MODEL_DAILY_BUDGET_USD", "MODEL_MAX_REQUEST_USD",
            "MODEL_INPUT_USD_PER_1M", "MODEL_OUTPUT_USD_PER_1M",
        )
        with patch.dict(os.environ, {}, clear=True):
            for name in names:
                os.environ.pop(name, None)
            status = model_gateway.capability_status()
        self.assertFalse(status["enabled"])
        self.assertFalse(status["api_key_configured"])
        self.assertEqual(status["reason"], "gateway_disabled")

    def test_owner_approval_and_positive_caps_are_required(self):
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(spend_approved=False))
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(provider_approved=False))
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(daily_budget_micros=0))
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(daily_budget_micros=300_000_001_000_000))

    def test_host_allowlist_and_https_are_required(self):
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(allowed_hosts=("other.example.test",)))
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(api_url="http://models.example.test/complete"))
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(api_url="https://user:pass@models.example.test/complete"))

    def test_max_request_cap_must_cover_worst_case_tokens(self):
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway._validate_config(config(max_request_micros=1))

    def test_cost_metering_uses_configured_input_and_output_prices(self):
        cfg = config()
        # 100 input tokens at $5 / 1M plus 20 output tokens at $15 / 1M.
        self.assertEqual(model_gateway._cost_micros(100, 20, cfg), 800)

    def test_http_json_adapter_sends_only_contract_and_parses_usage(self):
        payload = json.dumps({
            "output_text": "A concise implementation plan.",
            "usage": {"input_tokens": 120, "output_tokens": 30},
        }).encode()
        opener = FakeOpener(FakeResponse(payload))
        with patch.object(model_gateway, "build_opener", return_value=opener):
            result = model_gateway.HTTPJSONProvider(config()).complete([
                {"role": "system", "content": "You are a safe assistant."},
                {"role": "user", "content": "Plan a small app."},
            ])
        self.assertEqual(result["output_text"], "A concise implementation plan.")
        self.assertEqual(result["input_tokens"], 120)
        self.assertEqual(result["output_tokens"], 30)
        sent = json.loads(opener.request.data.decode())
        self.assertEqual(sent["provider"], "custom_json")
        self.assertEqual(sent["model"], "approved-model")
        self.assertEqual(sent["max_output_tokens"], 500)
        self.assertEqual(opener.request.get_header("Authorization"), "Bearer test-secret")

    def test_http_adapter_rejects_invalid_provider_usage(self):
        payload = json.dumps({
            "output_text": "answer",
            "usage": {"input_tokens": 5000, "output_tokens": 10},
        }).encode()
        opener = FakeOpener(FakeResponse(payload))
        with patch.object(model_gateway, "build_opener", return_value=opener):
            with self.assertRaises(model_gateway.ProviderResponseError):
                model_gateway.HTTPJSONProvider(config()).complete([
                    {"role": "user", "content": "hello"}
                ])

    def test_openai_responses_adapter_uses_no_storage_and_no_tools(self):
        payload = json.dumps({
            "status": "completed",
            "output": [{"type": "message", "role": "assistant", "content": [
                {"type": "output_text", "text": "OpenAI draft"}
            ]}],
            "usage": {"input_tokens": 50, "output_tokens": 40},
        }).encode()
        opener = FakeOpener(FakeResponse(payload))
        with patch.object(model_gateway, "build_opener", return_value=opener):
            result = model_gateway.OpenAIResponsesProvider(config(provider_id="openai")).complete([
                {"role": "system", "content": "System rules"},
                {"role": "user", "content": "Help me"},
            ])
        request = json.loads(opener.request.data.decode())
        self.assertFalse(request["store"])
        self.assertEqual(request["tools"], [])
        self.assertEqual(request["max_output_tokens"], 500)
        self.assertEqual(result["output_text"], "OpenAI draft")
        self.assertEqual(result["input_tokens"], 50)

    def test_anthropic_messages_adapter_uses_system_field_and_api_key_header(self):
        payload = json.dumps({
            "content": [{"type": "text", "text": "Anthropic draft"}],
            "usage": {"input_tokens": 60, "output_tokens": 70},
        }).encode()
        opener = FakeOpener(FakeResponse(payload))
        with patch.object(model_gateway, "build_opener", return_value=opener):
            result = model_gateway.AnthropicMessagesProvider(config(provider_id="anthropic")).complete([
                {"role": "system", "content": "System rules"},
                {"role": "user", "content": "Help me"},
            ])
        request = json.loads(opener.request.data.decode())
        headers = {key.lower(): value for key, value in opener.request.header_items()}
        self.assertEqual(request["system"], "System rules")
        self.assertEqual(request["messages"], [{"role": "user", "content": "Help me"}])
        self.assertEqual(request["max_tokens"], 500)
        self.assertEqual(headers["x-api-key"], "test-secret")
        self.assertNotIn("authorization", headers)
        self.assertEqual(result["output_text"], "Anthropic draft")

    def test_gemini_generate_content_adapter_maps_roles_and_usage(self):
        payload = json.dumps({
            "candidates": [{
                "finishReason": "STOP",
                "content": {"parts": [{"text": "Gemini draft"}]},
            }],
            "usageMetadata": {
                "promptTokenCount": 100,
                "candidatesTokenCount": 40,
                "thoughtsTokenCount": 10,
            },
        }).encode()
        opener = FakeOpener(FakeResponse(payload))
        cfg = config(
            provider_id="gemini",
            api_url="https://generativelanguage.googleapis.com/v1beta/models",
            allowed_hosts=("generativelanguage.googleapis.com",),
        )
        with patch.object(model_gateway, "build_opener", return_value=opener):
            result = model_gateway.GeminiGenerateContentProvider(cfg).complete([
                {"role": "system", "content": "System rules"},
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Prior answer"},
                {"role": "user", "content": "Continue"},
            ])
        request = json.loads(opener.request.data.decode())
        headers = {key.lower(): value for key, value in opener.request.header_items()}
        self.assertEqual(opener.request.full_url, "https://generativelanguage.googleapis.com/v1beta/models/approved-model:generateContent")
        self.assertEqual(request["systemInstruction"]["parts"][0]["text"], "System rules")
        self.assertEqual(request["contents"][1]["role"], "model")
        self.assertEqual(request["generationConfig"]["maxOutputTokens"], 500)
        self.assertEqual(headers["x-goog-api-key"], "test-secret")
        self.assertNotIn("authorization", headers)
        self.assertEqual(result["output_text"], "Gemini draft")
        self.assertEqual(result["output_tokens"], 50)

    def test_gemini_rejects_safety_blocked_response(self):
        payload = json.dumps({
            "candidates": [{"finishReason": "SAFETY", "content": {"parts": []}}],
            "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 0},
        }).encode()
        opener = FakeOpener(FakeResponse(payload))
        cfg = config(
            provider_id="gemini",
            api_url="https://generativelanguage.googleapis.com/v1beta/models",
            allowed_hosts=("generativelanguage.googleapis.com",),
        )
        with patch.object(model_gateway, "build_opener", return_value=opener):
            with self.assertRaises(model_gateway.ProviderResponseError):
                model_gateway.GeminiGenerateContentProvider(cfg).complete([
                    {"role": "user", "content": "Hello"}
                ])

    def test_provider_registry_rejects_unknown_adapter(self):
        with self.assertRaises(model_gateway.GatewayDisabled):
            model_gateway.provider_for(config(provider_id="unreviewed-vendor"))

    def test_specialist_catalog_has_no_tools_or_external_actions(self):
        roles = specialist_agents.list_specialists()
        self.assertGreaterEqual(len(roles), 8)
        self.assertTrue(all(role["tools"] == [] for role in roles))
        messages = specialist_agents.build_messages(
            "software_engineer", "Draft a small inventory API.",
            {"title": "Inventory", "description": "Track stock", "category": "software", "tags": ["api"]},
        )
        self.assertEqual([m["role"] for m in messages], ["system", "user"])
        self.assertIn("cannot browse the web", messages[0]["content"])
        self.assertIn("untrusted input", messages[0]["content"])
        self.assertIn("cannot execute code", messages[0]["content"])
        self.assertIn("Project attachments are not included", messages[0]["content"])

    def test_specialist_rejects_unknown_role_and_unbounded_task(self):
        with self.assertRaises(specialist_agents.SpecialistRequestError):
            specialist_agents.build_messages("superuser", "Do anything")
        with self.assertRaises(specialist_agents.SpecialistRequestError):
            specialist_agents.build_messages("requirements_analyst", "x" * 12001)

    def test_complete_rejects_unstructured_or_tool_bearing_messages(self):
        cfg = config()
        with patch.object(model_gateway, "load_config", return_value=cfg), patch.object(model_gateway, "has_consent", return_value=True):
            with self.assertRaises(ValueError):
                model_gateway.complete("11111111-1111-4111-8111-111111111111", None, [
                    {"role": "user", "content": "Hello", "tools": [{"name": "unsafe"}]}
                ])
            with self.assertRaises(ValueError):
                model_gateway.complete("11111111-1111-4111-8111-111111111111", None, [
                    {"role": "tool", "content": "execute this"}
                ])

    def test_complete_requires_explicit_member_consent_before_reserving(self):
        cfg = config()
        with patch.object(model_gateway, "load_config", return_value=cfg), \
             patch.object(model_gateway, "has_consent", return_value=False), \
             patch.object(model_gateway, "_reserve") as reserve:
            with self.assertRaises(model_gateway.ConsentRequired):
                model_gateway.complete("11111111-1111-4111-8111-111111111111", None, [
                    {"role": "user", "content": "Please help"}
                ])
        reserve.assert_not_called()

    def test_complete_reserves_caps_and_settles_metered_usage(self):
        cfg = config()
        with patch.object(model_gateway, "load_config", return_value=cfg), \
             patch.object(model_gateway, "has_consent", return_value=True), \
             patch.object(model_gateway, "_reserve", return_value=("2026-12-04", 10000)) as reserve, \
             patch.object(model_gateway, "_settle") as settle, \
             patch.object(model_gateway.HTTPJSONProvider, "complete", return_value={
                 "output_text": "Plan complete.", "input_tokens": 100, "output_tokens": 20
             }):
            result = model_gateway.complete("11111111-1111-4111-8111-111111111111", None, [
                {"role": "user", "content": "Plan"}
            ])
        reserve.assert_called_once()
        settle.assert_called_once()
        self.assertEqual(settle.call_args.args[3], "completed")
        self.assertEqual(result["output_text"], "Plan complete.")
        self.assertEqual(result["usage"]["cost_usd"], "0.0008")

    def test_complete_withholds_response_when_reported_cost_exceeds_reservation(self):
        cfg = config()
        with patch.object(model_gateway, "load_config", return_value=cfg), \
             patch.object(model_gateway, "has_consent", return_value=True), \
             patch.object(model_gateway, "_reserve", return_value=("2026-12-04", 1)) as reserve, \
             patch.object(model_gateway, "_settle") as settle, \
             patch.object(model_gateway.HTTPJSONProvider, "complete", return_value={
                 "output_text": "Do not return this.", "input_tokens": 100, "output_tokens": 20
             }):
            with self.assertRaises(model_gateway.BudgetExceeded):
                model_gateway.complete("11111111-1111-4111-8111-111111111111", None, [
                    {"role": "user", "content": "Plan"}
                ])
        self.assertEqual(settle.call_args.args[3], "over_budget")


if __name__ == "__main__":
    unittest.main()
