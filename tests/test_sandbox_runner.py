import os
import unittest
from unittest.mock import patch

import sandbox_runner


class SandboxRunnerReadinessTests(unittest.TestCase):
    def _status(self, group_id="sandbox-group-1", enabled="true"):
        env = {
            "RENDER_API_KEY": "test-key",
            "RENDER_WORKSPACE_ID": "test-workspace",
            "PROGRAM_SANDBOX_ENABLED": enabled,
            "RENDER_SERVICE_ID": sandbox_runner.CLONE_SERVICE_ID,
        }
        if group_id is not None:
            env["RENDER_SANDBOX_GROUP_ID"] = group_id
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"):
            return sandbox_runner.status()


    def test_master_service_identity_blocks_sandbox_even_when_all_other_settings_are_ready(self):
        env = {
            "RENDER_API_KEY": "test-key",
            "RENDER_WORKSPACE_ID": "test-workspace",
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-1",
            "PROGRAM_SANDBOX_ENABLED": "true",
            "RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"):
            result = sandbox_runner.status()
        self.assertFalse(result["clone_service_identity_verified"])
        self.assertEqual(result["service_scope"], "blocked")
        self.assertFalse(result["configured"])
        self.assertFalse(result["execution_enabled"])

    def test_unknown_service_identity_blocks_sandbox(self):
        env = {
            "RENDER_API_KEY": "test-key",
            "RENDER_WORKSPACE_ID": "test-workspace",
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-1",
            "PROGRAM_SANDBOX_ENABLED": "true",
            "RENDER_SERVICE_ID": "srv-unrecognized",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"):
            result = sandbox_runner.status()
        self.assertFalse(result["clone_service_identity_verified"])
        self.assertFalse(result["execution_enabled"])

    def test_execution_requires_explicit_sandbox_group(self):
        result = self._status(group_id=None)
        self.assertFalse(result["sandbox_group_configured"])
        self.assertFalse(result["configured"])
        self.assertFalse(result["enabled"])
        self.assertFalse(result["execution_enabled"])
        self.assertEqual(result["group_selection"], "blocked_no_group_selected")

    def test_explicit_group_and_owner_enabled_switch_are_required(self):
        result = self._status(group_id="sandbox-group-1", enabled="false")
        self.assertTrue(result["sandbox_group_configured"])
        self.assertTrue(result["configured"])
        self.assertFalse(result["enabled"])
        self.assertEqual(result["group_selection"], "explicit_configured_group")

    def test_explicit_group_and_enabled_switch_allow_readiness_only(self):
        result = self._status(group_id="sandbox-group-1", enabled="true")
        self.assertTrue(result["configured"])
        self.assertTrue(result["enabled"])
        self.assertEqual(result["network_policy"], "deny-all")
        self.assertFalse(result["guest_receives_render_api_key"])
        self.assertTrue(result["requires_authenticated_owner_and_per_run_approval"])

    def test_missing_credentials_still_blocks_execution(self):
        with patch.dict(os.environ, {
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-1",
            "PROGRAM_SANDBOX_ENABLED": "true",
        }, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"):
            result = sandbox_runner.status()
        self.assertFalse(result["credentials_configured"])
        self.assertFalse(result["configured"])
        self.assertFalse(result["enabled"])

    def test_old_sdk_version_blocks_sandbox_execution(self):
        env = {
            "RENDER_API_KEY": "test-key",
            "RENDER_WORKSPACE_ID": "test-workspace",
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-1",
            "PROGRAM_SANDBOX_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.9.9"):
            result = sandbox_runner.status()
        self.assertFalse(result["sdk_compatible"])
        self.assertFalse(result["configured"])
        self.assertFalse(result["execution_enabled"])

    def test_python_below_sdk_minimum_blocks_sandbox_execution(self):
        env = {
            "RENDER_API_KEY": "test-key",
            "RENDER_WORKSPACE_ID": "test-workspace",
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-1",
            "PROGRAM_SANDBOX_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"), patch.object(
            sandbox_runner.sys, "version_info", (3, 10, 9)
        ):
            result = sandbox_runner.status()
        self.assertFalse(result["python_compatible"])
        self.assertFalse(result["configured"])
        self.assertFalse(result["execution_enabled"])



class SandboxRunnerExecutionAdapterTests(unittest.TestCase):
    def _fake_render_modules(self, *, terminate_error=False, exit_code=0):
        import sys
        import types

        calls = {"create": None, "uploaded": None, "executed": None, "terminated": False}

        class NetworkPolicy:
            def __init__(self, *, type):
                self.type = type

        class SandboxExecOutput:
            def __init__(self, data):
                self.data = data

        class SandboxExecExit:
            def __init__(self, exit_code):
                self.exit_code = exit_code

        class FakeSandbox:
            id = "sbx-test-only"

        class FakeSandboxes:
            async def create(self, **kwargs):
                calls["create"] = kwargs
                return FakeSandbox()

            async def wait_until_running(self, sandbox_id, *, timeout_seconds):
                self.assert_sandbox_id(sandbox_id)
                calls["wait_timeout"] = timeout_seconds

            async def copy_to(self, sandbox_id, local_path, remote_path):
                self.assert_sandbox_id(sandbox_id)
                from pathlib import Path
                calls["uploaded"] = (Path(local_path).read_text(encoding="utf-8"), remote_path)

            async def exec(self, sandbox_id, command):
                self.assert_sandbox_id(sandbox_id)
                calls["executed"] = command
                yield SandboxExecOutput("sandbox output")
                yield SandboxExecExit(exit_code)

            async def terminate(self, sandbox_id):
                self.assert_sandbox_id(sandbox_id)
                if terminate_error:
                    raise RuntimeError("termination failed")
                calls["terminated"] = True

            @staticmethod
            def assert_sandbox_id(sandbox_id):
                if sandbox_id != "sbx-test-only":
                    raise AssertionError("unexpected sandbox identity")

        class FakeRenderAsync:
            def __init__(self):
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.RenderAsync = FakeRenderAsync
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.NetworkPolicy = NetworkPolicy
        sandbox_module.SandboxExecOutput = SandboxExecOutput
        sandbox_module.SandboxExecExit = SandboxExecExit
        return calls, {"render": render_module, "render.sandbox": sandbox_module}

    def test_execution_uses_deny_all_group_and_terminates_sandbox(self):
        calls, modules = self._fake_render_modules()
        with patch.dict("sys.modules", modules), patch.dict(os.environ, {
            "RENDER_SANDBOX_GROUP_ID": "sbg-clone-test",
            "RENDER_API_KEY": "must-not-be-forwarded",
        }, clear=True):
            result = sandbox_runner._execute_async
            import asyncio
            outcome = asyncio.run(result("print('safe')"))

        self.assertEqual(outcome["status"], "passed")
        self.assertEqual(outcome["output"], "sandbox output")
        self.assertEqual(calls["create"]["sandbox_group_id"], "sbg-clone-test")
        self.assertEqual(calls["create"]["network_policy"].type, "deny-all")
        self.assertNotIn("env", calls["create"])
        self.assertEqual(calls["uploaded"], ("print('safe')", "/tmp/main.py"))
        self.assertTrue(calls["terminated"])

    def test_cancellation_terminates_sandbox_without_running_source(self):
        calls, modules = self._fake_render_modules()
        created = []
        with patch.dict("sys.modules", modules), patch.dict(os.environ, {
            "RENDER_SANDBOX_GROUP_ID": "sbg-clone-test",
        }, clear=True):
            import asyncio
            outcome = asyncio.run(sandbox_runner._execute_async(
                "print('must not run')",
                on_created=created.append,
                should_cancel=lambda: True,
            ))
        self.assertEqual(outcome["status"], "cancelled")
        self.assertEqual(created, ["sbx-test-only"])
        self.assertIsNone(calls["uploaded"])
        self.assertIsNone(calls["executed"])
        self.assertTrue(calls["terminated"])

    def test_unconfirmed_termination_turns_result_into_execution_error(self):
        _, modules = self._fake_render_modules(terminate_error=True)
        with patch.dict("sys.modules", modules), patch.dict(os.environ, {
            "RENDER_SANDBOX_GROUP_ID": "sbg-clone-test",
        }, clear=True):
            import asyncio
            with self.assertRaisesRegex(sandbox_runner.SandboxExecutionError, "termination could not be confirmed"):
                asyncio.run(sandbox_runner._execute_async("print('safe')"))

    def test_missing_execution_enablement_blocks_before_provider_import(self):
        with patch.object(sandbox_runner, "status", return_value={"enabled": False}):
            with self.assertRaises(sandbox_runner.SandboxUnavailable):
                sandbox_runner.execute_python("print('not run')")


if __name__ == "__main__":
    unittest.main()
