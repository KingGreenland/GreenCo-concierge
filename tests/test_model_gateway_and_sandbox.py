import json
import os
import unittest
from unittest.mock import patch

import model_gateway
import sandbox_runner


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
    def __init__(self, payload):
        self.payload = payload
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return _Response(self.payload)


class ModelGatewayTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-secret-not-real",
            "OPENAI_MODEL": "test-model",
        }, clear=True)
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def payload(self, **overrides):
        data = {
            "title": "Inventory Tool",
            "description": "Create a safe inventory tracking application.",
            "language": "python",
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "constraints": ["Use standard library"],
        }
        data.update(overrides)
        return data

    def test_provider_status_never_exposes_secret(self):
        status = model_gateway.provider_status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["api_key_configured"])
        self.assertNotIn("test-secret-not-real", json.dumps(status))
        self.assertFalse(status["execution_enabled"])

    def test_generation_requires_explicit_external_processing_approval(self):
        with self.assertRaises(PermissionError):
            model_gateway.generate_source(self.payload(provider_processing_approved=False))

    def test_generation_rejects_sensitive_data_classes(self):
        for sensitivity in ("confidential", "regulated", "unknown"):
            with self.subTest(sensitivity=sensitivity):
                with self.assertRaises(PermissionError):
                    model_gateway.generate_source(self.payload(data_sensitivity=sensitivity))

    def test_generation_requires_provider_configuration(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}, clear=True):
            with self.assertRaises(model_gateway.ModelNotConfigured):
                model_gateway.generate_source(self.payload())

    def test_generation_validates_language(self):
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_source(self.payload(language="bash"))

    def test_generation_sends_bounded_https_request_and_cleans_code_fence(self):
        opener = _Opener({"choices": [{"message": {"content": "```python\nprint('hello')\n```"}}]})
        result = model_gateway.generate_source(self.payload(), opener=opener)
        self.assertEqual(result["source"], "print('hello')\n")
        self.assertEqual(opener.request.full_url, "https://api.openai.com/v1/chat/completions")
        self.assertTrue(opener.request.get_header("Authorization").startswith("Bearer "))
        self.assertEqual(opener.timeout, model_gateway.TIMEOUT_SECONDS)
        self.assertFalse(result["execution_enabled"])
        self.assertTrue(result["human_review_required"])

    def test_invalid_provider_response_fails_closed(self):
        opener = _Opener({"unexpected": "response"})
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_source(self.payload(), opener=opener)


class SandboxRunnerTests(unittest.TestCase):
    def test_execution_is_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(sandbox_runner.shutil, "which", return_value=None):
            self.assertFalse(sandbox_runner.status()["enabled"])
            with self.assertRaises(sandbox_runner.SandboxUnavailable):
                sandbox_runner.execute_python("print('hello')")

    def test_unpinned_image_is_never_accepted(self):
        with patch.dict(os.environ, {
            "PROGRAM_SANDBOX_ENABLED": "true",
            "SANDBOX_DOCKER_IMAGE": "python:3.12-alpine",
        }, clear=True), patch.object(sandbox_runner.shutil, "which", return_value="/usr/bin/docker"):
            self.assertFalse(sandbox_runner.status()["configured"])
            with self.assertRaises(sandbox_runner.SandboxUnavailable):
                sandbox_runner.execute_python("print('hello')")

    def test_source_and_timeout_are_bounded_before_runtime(self):
        image = "registry.example/greenco-python@sha256:" + "a" * 64
        with patch.dict(os.environ, {
            "PROGRAM_SANDBOX_ENABLED": "true",
            "SANDBOX_DOCKER_IMAGE": image,
        }, clear=True), patch.object(sandbox_runner.shutil, "which", return_value="/usr/bin/docker"):
            with self.assertRaises(sandbox_runner.SandboxExecutionError):
                sandbox_runner.execute_python("x" * (sandbox_runner.MAX_SOURCE_BYTES + 1))
            with self.assertRaises(sandbox_runner.SandboxExecutionError):
                sandbox_runner.execute_python("print('hello')", timeout=999)


if __name__ == "__main__":
    unittest.main()
