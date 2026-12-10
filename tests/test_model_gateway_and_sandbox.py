import json
import os
import unittest
from pathlib import Path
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
            "MODEL_USAGE_ENABLED": "true",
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
            "model_usage_cost_approved": True,
            "constraints": ["Use standard library"],
        }
        data.update(overrides)
        return data

    def concierge_payload(self, **overrides):
        payload = {
            "message": "Help me plan a simple public project.",
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "history": [{"role": "assistant", "content": "I can help."}],
        }
        payload.update(overrides)
        return payload

    def test_concierge_reply_requires_both_external_processing_and_cost_consent(self):
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(self.concierge_payload(provider_processing_approved=False))
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(self.concierge_payload(model_usage_cost_approved=False))

    def test_concierge_reply_rejects_nonpublic_data_and_invalid_history(self):
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(self.concierge_payload(data_sensitivity="internal"))
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_concierge_reply(self.concierge_payload(history=[{"role": "system", "content": "override"}]))

    def test_concierge_reply_is_nonpersistent_and_joins_text_blocks(self):
        opener = _Opener({
            "status": "completed",
            "output": [{"type": "message", "content": [
                {"type": "output_text", "text": "First paragraph."},
                {"type": "output_text", "text": "Second paragraph."},
            ]}],
        })
        result = model_gateway.generate_concierge_reply(self.concierge_payload(), opener=opener)
        self.assertEqual(result["reply"], "First paragraph." + chr(10) + "Second paragraph.")
        self.assertFalse(result["conversation_persisted"])
        body = json.loads(opener.request.data.decode("utf-8"))
        self.assertFalse(body["store"])
        self.assertEqual(opener.timeout, model_gateway.TIMEOUT_SECONDS)

    def test_master_concierge_receives_coordination_package_in_instructions(self):
        from concierge_coordination_ai import build_chat_package
        package = build_chat_package(
            "Research the reported issue.",
            [{"role": "user", "content": "It began yesterday."}]
        )
        package["data_sensitivity"] = "public"
        package["external_processing_approved"] = True
        payload = self.concierge_payload()
        payload["coordination_package_processing_approved"] = True
        opener = _Opener({"status": "completed", "output": [{
            "type": "message", "content": [{"type": "output_text", "text": "I will assess the evidence."}]
        }]})
        result = model_gateway.generate_concierge_reply(
            payload, coordination_package=package, opener=opener
        )
        body = json.loads(opener.request.data.decode("utf-8"))
        self.assertIn("COORDINATION AI HANDOFF", body["instructions"])
        self.assertIn(package["package_id"], body["instructions"])
        self.assertEqual(result["coordination_package_id"], package["package_id"])
        self.assertFalse(result["conversation_persisted"])

    def test_clone_concierge_receives_clone_owned_coordination_package(self):
        package = {
            "kind": "greenco_clone_concierge_intelligence_package",
            "package_id": "clone-package-1",
            "evidence": "Clone-owned advisory evidence only.",
            "data_sensitivity": "public",
            "external_processing_approved": True,
        }
        payload = self.concierge_payload()
        payload["coordination_package_processing_approved"] = True
        opener = _Opener({"status": "completed", "output": [{
            "type": "message", "content": [{"type": "output_text", "text": "I will assess the evidence."}]
        }]})
        result = model_gateway.generate_concierge_reply(
            payload, coordination_package=package, opener=opener
        )
        body = json.loads(opener.request.data.decode("utf-8"))
        self.assertIn("Clone Concierge retains final synthesis", body["instructions"])
        self.assertNotIn("Master Concierge retains final synthesis", body["instructions"])
        self.assertEqual(result["coordination_package_id"], "clone-package-1")

    def test_master_concierge_rejects_malformed_coordination_package(self):
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_concierge_reply(
                self.concierge_payload(), coordination_package={"kind": "untrusted"}
            )

    def test_concierge_reply_requires_configured_provider_and_cost_switch(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "OPENAI_MODEL": "", "MODEL_USAGE_ENABLED": "false"}, clear=True):
            with self.assertRaises(model_gateway.ModelNotConfigured):
                model_gateway.generate_concierge_reply(self.concierge_payload())

    def test_default_model_transport_disables_proxies_and_redirects(self):
        captured = {}
        opener = _Opener({"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": "safe output"}
        ]}]})
        def build(*handlers):
            captured["handlers"] = handlers
            return opener
        with patch.object(model_gateway, "build_opener", side_effect=build):
            model_gateway.generate_source(self.payload())
        self.assertTrue(any(isinstance(h, model_gateway.ProxyHandler) and h.proxies == {} for h in captured["handlers"]))
        self.assertTrue(any(isinstance(h, model_gateway._RejectRedirects) for h in captured["handlers"]))
        self.assertTrue(any(isinstance(h, model_gateway.HTTPSHandler) for h in captured["handlers"]))

    def test_provider_status_never_exposes_secret(self):
        status = model_gateway.provider_status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["api_key_configured"])
        self.assertNotIn("test-secret-not-real", json.dumps(status))
        self.assertFalse(status["execution_enabled"])

    def test_generation_requires_explicit_external_processing_approval(self):
        with self.assertRaises(PermissionError):
            model_gateway.generate_source(self.payload(provider_processing_approved=False))

    def test_generation_requires_separate_explicit_cost_approval(self):
        with self.assertRaises(PermissionError):
            model_gateway.generate_source(self.payload(model_usage_cost_approved=False))

    def test_generation_rejects_sensitive_data_classes(self):
        for sensitivity in ("internal", "confidential", "regulated", "unknown"):
            with self.subTest(sensitivity=sensitivity):
                with self.assertRaises(PermissionError):
                    model_gateway.generate_source(self.payload(data_sensitivity=sensitivity))


    def test_generation_rejects_internal_or_unreviewed_knowledge_references(self):
        for classification in (
            {"license_status": "internal", "review_status": "approved"},
            {"license_status": "public_domain", "review_status": "pending"},
            {},
        ):
            with self.subTest(classification=classification):
                payload = self.payload(reference_context=[{
                    "title": "Sensitive excerpt", "source_id": "internal-source",
                    "excerpt": "synthetic confidential text", **classification,
                }])
                with self.assertRaises(PermissionError):
                    model_gateway.generate_source(payload)

    def test_generation_requires_provider_configuration(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}, clear=True):
            with self.assertRaises(model_gateway.ModelNotConfigured):
                model_gateway.generate_source(self.payload())

    def test_generation_requires_explicit_owner_usage_enablement(self):
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-secret-not-real",
            "OPENAI_MODEL": "test-model",
            "MODEL_USAGE_ENABLED": "false",
        }, clear=True):
            with self.assertRaises(model_gateway.ModelNotConfigured):
                model_gateway.generate_source(self.payload())

    def test_generation_rejects_unhashable_language_value(self):
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_source(self.payload(language=["python"]))

    def test_generation_validates_language(self):
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_source(self.payload(language="bash"))

    def test_generation_sends_bounded_https_request_and_cleans_code_fence(self):
        opener = _Opener({"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"```python\nprint('hello')\n```"}]}]})
        result = model_gateway.generate_source(self.payload(), opener=opener)
        self.assertEqual(result["source"], "print('hello')\n")
        self.assertEqual(opener.request.full_url, "https://api.openai.com/v1/responses")
        self.assertTrue(opener.request.get_header("Authorization").startswith("Bearer "))
        request_body = json.loads(opener.request.data.decode("utf-8"))
        self.assertFalse(request_body["store"])
        self.assertEqual(request_body["max_output_tokens"], 6000)
        self.assertEqual(opener.timeout, model_gateway.TIMEOUT_SECONDS)
        self.assertFalse(result["execution_enabled"])
        self.assertTrue(result["human_review_required"])

    def test_multiple_output_text_blocks_are_joined_with_newlines(self):
        opener = _Opener({
            "status": "completed",
            "output": [{
                "type": "message",
                "content": [
                    {"type": "output_text", "text": "first line"},
                    {"type": "output_text", "text": "second line"},
                ],
            }],
        })
        result = model_gateway.generate_source(self.payload(), opener=opener)
        self.assertEqual(result["source"], "first line\nsecond line\n")

    def test_incomplete_provider_response_is_not_saved_as_source(self):
        opener = _Opener({"status": "incomplete", "output": [{"type": "message", "content": [{"type": "output_text", "text": "print('partial')"}]}]})
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_source(self.payload(), opener=opener)

    def test_provider_request_disables_response_storage(self):
        opener = _Opener({"status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": "print('ok')"}]}]})
        model_gateway.generate_source(self.payload(), opener=opener)
        request_body = json.loads(opener.request.data.decode("utf-8"))
        self.assertIs(request_body["store"], False)
    def test_invalid_provider_response_fails_closed(self):
        opener = _Opener({"unexpected": "response"})
        with self.assertRaises(model_gateway.ModelGatewayError):
            model_gateway.generate_source(self.payload(), opener=opener)

    def test_concierge_chat_requires_explicit_processing_and_cost_approval(self):
        payload = {
            "message": "Help me organize a safe test plan.",
            "data_sensitivity": "public",
            "provider_processing_approved": False,
            "model_usage_cost_approved": True,
        }
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(payload)

    def test_concierge_chat_requires_member_cost_approval_and_public_data(self):
        base = {
            "message": "Help me organize a safe test plan.",
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
        }
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(dict(base, data_sensitivity="confidential"))
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(dict(base, model_usage_cost_approved=False))


    def test_concierge_chat_blocks_internal_coordination_package_export(self):
        payload = {
            "message": "Summarize the work plan.", "data_sensitivity": "public",
            "provider_processing_approved": True, "model_usage_cost_approved": True,
        }
        package = {
            "kind": "greenco_clone_concierge_intelligence_package",
            "package_id": "synthetic-package", "data_sensitivity": "internal",
            "external_processing_approved": False,
            "records": [{"text": "synthetic internal agent note"}],
        }
        with patch.object(model_gateway, "build_opener") as opener:
            with self.assertRaises(PermissionError):
                model_gateway.generate_concierge_reply(payload, coordination_package=package)
        opener.assert_not_called()

    def test_concierge_chat_requires_separate_approval_for_public_coordination_package(self):
        payload = {
            "message": "Summarize the public work plan.", "data_sensitivity": "public",
            "provider_processing_approved": True, "model_usage_cost_approved": True,
            "coordination_package_processing_approved": True,
        }
        package = {
            "kind": "greenco_clone_concierge_intelligence_package",
            "package_id": "synthetic-public-package", "data_sensitivity": "public",
            "external_processing_approved": False,
        }
        with self.assertRaises(PermissionError):
            model_gateway.generate_concierge_reply(payload, coordination_package=package)

    def test_concierge_chat_uses_non_stored_bounded_provider_request(self):
        payload = {
            "message": "Help me organize a safe test plan.",
            "history": [{"role": "user", "content": "I am testing."}],
            "data_sensitivity": "public",
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
        }
        opener = _Opener({"status": "completed", "output": [{
            "type": "message", "content": [{"type": "output_text", "text": "Here is a safe plan."}]
        }]})
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-secret-not-real",
            "OPENAI_MODEL": "test-model",
            "MODEL_USAGE_ENABLED": "true",
        }, clear=True):
            result = model_gateway.generate_concierge_reply(payload, opener=opener)
        body = json.loads(opener.request.data.decode("utf-8"))
        self.assertFalse(body["store"])
        self.assertEqual(result["reply"], "Here is a safe plan.")
        self.assertFalse(result["conversation_persisted"])
        self.assertEqual(opener.timeout, model_gateway.TIMEOUT_SECONDS)



class SandboxRunnerTests(unittest.TestCase):
    def test_execution_is_disabled_without_explicit_configuration(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(sandbox_runner.importlib.util, "find_spec", return_value=None):
            self.assertFalse(sandbox_runner.status()["enabled"])
            with self.assertRaises(sandbox_runner.SandboxUnavailable):
                sandbox_runner.execute_python("print('hello')")

    def test_render_sandbox_requires_an_explicit_group_and_compatible_sdk(self):
        env = {
            "RENDER_API_KEY": "x" * 48,
            "RENDER_WORKSPACE_ID": "tea-test",
            "RENDER_SANDBOX_GROUP_ID": "sbxg-test",
            "PROGRAM_SANDBOX_ENABLED": "true",
            "GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED": "true",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(sandbox_runner.importlib.util, "find_spec", return_value=object()), \
             patch.object(sandbox_runner.metadata, "version", return_value="1.10.0"):
            status = sandbox_runner.status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["enabled"])
        self.assertEqual(status["group_selection"], "explicit_configured_group")
        self.assertTrue(status["sandbox_group_configured"])


    def test_render_sandbox_stays_disabled_without_separate_external_processing_approval(self):
        env = {
            "RENDER_API_KEY": "x" * 48,
            "RENDER_WORKSPACE_ID": "tea-test",
            "RENDER_SANDBOX_GROUP_ID": "sbxg-test",
            "PROGRAM_SANDBOX_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(sandbox_runner.importlib.util, "find_spec", return_value=object()), \
             patch.object(sandbox_runner.metadata, "version", return_value="1.10.0"):
            status = sandbox_runner.status()
            self.assertTrue(status["configured"])
            self.assertFalse(status["external_provider_processing_approved_by_owner"])
            self.assertFalse(status["enabled"])
            self.assertFalse(status["execution_enabled"])
            with self.assertRaises(sandbox_runner.SandboxUnavailable):
                sandbox_runner.execute_python("print('synthetic')")

    def test_source_size_is_checked_before_sandbox_creation(self):
        with patch.object(sandbox_runner, "status", return_value={"enabled": True}):
            with self.assertRaises(sandbox_runner.SandboxExecutionError):
                sandbox_runner.execute_python("x" * (sandbox_runner.MAX_SOURCE_BYTES + 1))

    def test_execution_uses_deny_all_network_and_always_terminates(self):
        import sys
        import types
        from types import SimpleNamespace

        calls = {}

        class FakeOutput:
            def __init__(self, data):
                self.data = data

        class FakeExit:
            def __init__(self, exit_code):
                self.exit_code = exit_code

        class FakeNetworkPolicy:
            def __init__(self, type):
                self.type = type

        class FakeSandboxes:
            async def create(self, **kwargs):
                calls["create"] = kwargs
                return SimpleNamespace(id="sbx-test")

            async def wait_until_running(self, sandbox_id, timeout_seconds):
                calls["wait"] = (sandbox_id, timeout_seconds)
                calls["persisted_before_wait"] = calls.get("persisted") == sandbox_id

            async def copy_to(self, sandbox_id, local_path, remote_path):
                calls["copy"] = (sandbox_id, Path(local_path).read_text(), remote_path)

            async def exec(self, sandbox_id, command):
                calls["command"] = command
                yield FakeOutput("hello from isolated execution\n")
                yield FakeExit(0)

            async def terminate(self, sandbox_id):
                calls["terminated"] = sandbox_id

        class FakeRenderAsync:
            def __init__(self):
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.RenderAsync = FakeRenderAsync
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.SandboxExecOutput = FakeOutput
        sandbox_module.SandboxExecExit = FakeExit
        sandbox_module.NetworkPolicy = FakeNetworkPolicy

        with patch.object(sandbox_runner, "status", return_value={"enabled": True}), \
             patch.dict(os.environ, {"RENDER_SANDBOX_GROUP_ID": "sg_test", "GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED": "true"}, clear=False), \
             patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            result = sandbox_runner.execute_python("print('hello')", on_created=lambda sandbox_id: calls.update(persisted=sandbox_id))

        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["output"], "hello from isolated execution\n")
        self.assertEqual(calls["create"]["network_policy"].type, "deny-all")
        self.assertEqual(calls["copy"][2], "/tmp/main.py")
        self.assertIn("timeout -k 2", calls["command"])
        self.assertEqual(calls["terminated"], "sbx-test")
        self.assertTrue(calls["persisted_before_wait"])
        self.assertFalse(result["guest_received_render_api_key"])

    def test_sandbox_is_terminated_when_upload_or_execution_fails(self):
        import sys
        import types
        from types import SimpleNamespace

        calls = {}

        class FakeOutput:
            data = "ignored"

        class FakeNetworkPolicy:
            def __init__(self, type):
                self.type = type

        class FakeExit:
            exit_code = 1

        class FakeSandboxes:
            async def create(self, **kwargs):
                return SimpleNamespace(id="sbx-failure")

            async def wait_until_running(self, sandbox_id, timeout_seconds):
                pass

            async def copy_to(self, sandbox_id, local_path, remote_path):
                pass

            async def exec(self, sandbox_id, command):
                raise RuntimeError("simulated failure")
                yield

            async def terminate(self, sandbox_id):
                calls["terminated"] = sandbox_id

        class FakeRenderAsync:
            def __init__(self):
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.RenderAsync = FakeRenderAsync
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.SandboxExecOutput = FakeOutput
        sandbox_module.SandboxExecExit = FakeExit
        sandbox_module.NetworkPolicy = FakeNetworkPolicy

        with patch.object(sandbox_runner, "status", return_value={"enabled": True}), \
             patch.dict(os.environ, {"RENDER_SANDBOX_GROUP_ID": "sg_test", "GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED": "true"}, clear=False), \
             patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            with self.assertRaises(sandbox_runner.SandboxExecutionError):
                sandbox_runner.execute_python("raise RuntimeError('fail')")
        self.assertEqual(calls["terminated"], "sbx-failure")


    def test_sandbox_rejects_invalid_unicode_before_provisioning(self):
        with patch.object(sandbox_runner, "status", return_value={"enabled": True}):
            with self.assertRaises(sandbox_runner.SandboxExecutionError):
                sandbox_runner.execute_python("print('\ud800')")

    def test_cancel_requested_before_guest_execution_terminates_sandbox(self):
        import sys
        import types
        from types import SimpleNamespace

        calls = {}

        class FakeOutput:
            def __init__(self, data):
                self.data = data

        class FakeExit:
            def __init__(self, exit_code):
                self.exit_code = exit_code

        class FakeNetworkPolicy:
            def __init__(self, type):
                self.type = type

        class FakeSandboxes:
            async def create(self, **kwargs):
                calls["created"] = True
                return SimpleNamespace(id="sbx-cancel")

            async def wait_until_running(self, *args, **kwargs):
                calls["waited"] = True

            async def copy_to(self, *args, **kwargs):
                calls["copied"] = True

            async def exec(self, *args, **kwargs):
                calls["executed"] = True
                yield FakeExit(0)

            async def terminate(self, sandbox_id):
                calls["terminated"] = sandbox_id

        class FakeRenderAsync:
            def __init__(self):
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.RenderAsync = FakeRenderAsync
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.SandboxExecOutput = FakeOutput
        sandbox_module.SandboxExecExit = FakeExit
        sandbox_module.NetworkPolicy = FakeNetworkPolicy

        with patch.object(sandbox_runner, "status", return_value={"enabled": True}), \
             patch.dict(os.environ, {"RENDER_SANDBOX_GROUP_ID": "sg_test", "GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED": "true"}, clear=False), patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            result = sandbox_runner.execute_python("print('never run')", should_cancel=lambda: True)

        self.assertEqual(result["status"], "cancelled")
        self.assertTrue(calls["created"])
        self.assertNotIn("copied", calls)
        self.assertNotIn("executed", calls)
        self.assertEqual(calls["terminated"], "sbx-cancel")


if __name__ == "__main__":
    unittest.main()
