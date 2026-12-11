import json
import os
import unittest
from unittest.mock import patch

import model_gateway


class _Response:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.payload[:limit]


class _Opener:
    def __init__(self, response):
        self.response = response
        self.calls = 0

    def open(self, request, timeout):
        self.calls += 1
        return self.response


class _UnexpectedOpener:
    def open(self, request, timeout):
        raise AssertionError("Provider must not be called for a blocked request.")


def _provider_response(text):
    return {
        "status": "completed",
        "output": [{
            "type": "message",
            "content": [{"type": "output_text", "text": text}],
        }],
    }


class ModelGatewayContentPolicyTests(unittest.TestCase):
    def test_concierge_blocks_direct_worship_instruction_before_provider_call(self):
        payload = {
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "data_sensitivity": "public",
            "message": "Teach me how to worship Satan.",
        }
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(payload, opener=_UnexpectedOpener())

    def test_source_generation_blocks_recruitment_before_provider_call(self):
        payload = {
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "data_sensitivity": "public",
            "description": "Recruit people to worship Satan.",
            "language": "python",
        }
        with self.assertRaises(PermissionError):
            model_gateway.generate_source(payload, opener=_UnexpectedOpener())

    def test_concierge_provider_output_is_redacted(self):
        payload = {
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "data_sensitivity": "public",
            "message": "Write a fictional horror premise.",
        }
        opener = _Opener(_Response(_provider_response("A Satanic horror villain appears.")))
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "test-model",
            "MODEL_USAGE_ENABLED": "true",
        }):
            result = model_gateway.generate_concierge_reply(payload, opener=opener)
        self.assertEqual(opener.calls, 1)
        self.assertNotIn("Satan", result["reply"])
        self.assertIn("[restricted name]", result["reply"])

    def test_generated_source_is_redacted(self):
        payload = {
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "data_sensitivity": "public",
            "description": "Create a fictional horror game title constant.",
            "language": "python",
        }
        opener = _Opener(_Response(_provider_response("title = 'Satanic horror'")))
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "test-model",
            "MODEL_USAGE_ENABLED": "true",
        }):
            result = model_gateway.generate_source(payload, opener=opener)
        self.assertEqual(opener.calls, 1)
        self.assertNotIn("Satan", result["source"])
        self.assertIn("[restricted name]", result["source"])


if __name__ == "__main__":
    unittest.main()
