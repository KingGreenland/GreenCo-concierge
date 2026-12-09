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
    def __init__(self, payload):
        self.payload = payload
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return _Response(self.payload)


class ModelProjectGenerationTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "OPENAI_API_KEY": "test-secret-not-real",
            "OPENAI_MODEL": "test-model",
            "MODEL_USAGE_ENABLED": "true",
        }
        self.payload = {
            "title": "Small utility",
            "description": "Create a simple Python greeting utility.",
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "constraints": ["Use Python standard library"],
        }
        self.files = [
            {"path": "main.py", "source": "def greeting():\n    return 'hello'\n"},
            {"path": "tests/test_main.py", "source": "import unittest\nfrom main import greeting\n\nclass GreetingTests(unittest.TestCase):\n    def test_greeting(self):\n        self.assertEqual(greeting(), 'hello')\n"},
        ]

    def opener(self, files=None):
        output = json.dumps({"files": files if files is not None else self.files})
        return _Opener({
            "status": "completed",
            "output": [{"type": "message", "content": [{"type": "output_text", "text": output}]}],
        })

    def test_generates_complete_project_and_requires_review(self):
        opener = self.opener()
        with patch.dict(os.environ, self.env, clear=True):
            result = model_gateway.generate_project(self.payload, opener=opener)
        self.assertEqual(result["file_count"], 2)
        self.assertIn("main.py", result["files"])
        self.assertIn("tests/test_main.py", result["files"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])
        self.assertTrue(result["human_review_required"])
        self.assertEqual(opener.request.full_url, "https://api.openai.com/v1/responses")
        body = json.loads(opener.request.data.decode("utf-8"))
        self.assertFalse(body["store"])
        self.assertEqual(body["text"]["format"]["type"], "json_object")

    def test_generation_requires_external_processing_approval(self):
        payload = dict(self.payload, provider_processing_approved=False)
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(PermissionError):
                model_gateway.generate_project(payload, opener=self.opener())

    def test_generation_requires_cost_approval(self):
        payload = dict(self.payload, model_usage_cost_approved=False)
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(PermissionError):
                model_gateway.generate_project(payload, opener=self.opener())

    def test_generation_rejects_nonpublic_data(self):
        payload = dict(self.payload, data_sensitivity="confidential")
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(PermissionError):
                model_gateway.generate_project(payload, opener=self.opener())

    def test_generation_requires_owner_usage_switch(self):
        env = dict(self.env, MODEL_USAGE_ENABLED="false")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(model_gateway.ModelNotConfigured):
                model_gateway.generate_project(self.payload, opener=self.opener())

    def test_generation_rejects_path_traversal(self):
        files = self.files + [{"path": "../escape.py", "source": "print('bad')\n"}]
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(model_gateway.ModelGatewayError):
                model_gateway.generate_project(self.payload, opener=self.opener(files))

    def test_generation_requires_regression_tests(self):
        files = [{"path": "main.py", "source": "print('hello')\n"}]
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(model_gateway.ModelGatewayError):
                model_gateway.generate_project(self.payload, opener=self.opener(files))

    def test_generation_rejects_duplicate_paths(self):
        files = self.files + [dict(self.files[0])]
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(model_gateway.ModelGatewayError):
                model_gateway.generate_project(self.payload, opener=self.opener(files))

    def test_generation_rejects_unsupported_file_types(self):
        files = self.files + [{"path": "payload.exe", "source": "not allowed"}]
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(model_gateway.ModelGatewayError):
                model_gateway.generate_project(self.payload, opener=self.opener(files))


if __name__ == "__main__":
    unittest.main()
