import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import sandbox_executor as sx


class FakeOutput:
    def __init__(self, stream, data):
        self.stream = stream
        self.data = data


class FakeExit:
    def __init__(self, exit_code):
        self.exit_code = exit_code


class FakeSandboxes:
    def __init__(self, events=None, terminate_error=None):
        self.events = events or [FakeOutput("stdout", "ok\n"), FakeExit(0)]
        self.terminate_error = terminate_error
        self.create_kwargs = None
        self.command = None
        self.terminated = []

    async def create(self, **kwargs):
        self.create_kwargs = kwargs
        return SimpleNamespace(id="sbx-test-123")

    async def wait_until_running(self, sandbox_id, **kwargs):
        self.ready_id = sandbox_id
        return SimpleNamespace(id=sandbox_id, status="running")

    async def copy_to(self, sandbox_id, local_path, remote_path):
        self.upload = (sandbox_id, local_path, remote_path)

    def exec(self, sandbox_id, command):
        self.command = command
        async def stream():
            for event in self.events:
                yield event
        return stream()

    async def terminate(self, sandbox_id):
        self.terminated.append(sandbox_id)
        if self.terminate_error:
            raise self.terminate_error


class FakeRenderAsync:
    def __init__(self, sandboxes):
        self.sandboxes = sandboxes


class SandboxExecutorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.approvals = {
            "CODE_EXECUTION_ENABLED": "true",
            "CODE_EXECUTION_PROVIDER_APPROVED": "true",
            "CODE_EXECUTION_BILLING_APPROVED": "true",
            "RENDER_API_KEY": "test-key-not-used",
            "RENDER_WORKSPACE_ID": "tea-test",
        }

    async def test_disabled_by_default_and_never_falls_back_to_local_execution(self):
        with patch.dict(os.environ, {}, clear=True):
            status = sx.capability_status()
            with patch.object(sx, "_load_sdk", side_effect=AssertionError("SDK must not load")):
                result = await sx.execute_python("print('must not run')")
            self.assertFalse(status["available"])
            self.assertFalse(status["public_web_process_executes_code"])
            self.assertEqual(status["network_policy"], "deny-all")
            self.assertEqual(result["status"], "disabled")

    def test_source_validation_rejects_empty_oversized_and_null_bytes(self):
        for source in ("", "  ", "print('x')\x00"):
            with self.assertRaises(ValueError):
                sx.validate_source(source)
        with self.assertRaises(ValueError):
            sx.validate_source("x" * (sx.MAX_SOURCE_BYTES + 1))

    async def test_success_uses_deny_all_and_always_terminates(self):
        sandboxes = FakeSandboxes()
        with patch.dict(os.environ, self.approvals, clear=True):
            with patch.object(sx, "_load_sdk", return_value=(
                lambda: FakeRenderAsync(sandboxes),
                lambda **kwargs: SimpleNamespace(**kwargs),
                FakeOutput,
                FakeExit,
            )):
                result = await sx.execute_python("print('ok')")
        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["cleanup_confirmed"])
        self.assertEqual(result["sandbox_id"], "sbx-test-123")
        self.assertEqual(sandboxes.create_kwargs["network_policy"].type, "deny-all")
        self.assertEqual(sandboxes.create_kwargs["plan"], "1c-2g")
        self.assertEqual(sandboxes.create_kwargs["env"], {})
        self.assertIn("resource.setrlimit", sandboxes.command)
        self.assertIn("RLIMIT_AS", sandboxes.command)
        self.assertIn("python -I -S", sandboxes.command)
        self.assertEqual(sandboxes.terminated, ["sbx-test-123"])

    async def test_nonzero_exit_is_failed_and_still_terminated(self):
        sandboxes = FakeSandboxes(events=[FakeOutput("stderr", "bad"), FakeExit(2)])
        with patch.dict(os.environ, self.approvals, clear=True):
            with patch.object(sx, "_load_sdk", return_value=(
                lambda: FakeRenderAsync(sandboxes),
                lambda **kwargs: SimpleNamespace(**kwargs),
                FakeOutput,
                FakeExit,
            )):
                result = await sx.execute_python("raise SystemExit(2)")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["exit_code"], 2)
        self.assertTrue(result["cleanup_confirmed"])

    async def test_missing_exit_event_is_unknown(self):
        sandboxes = FakeSandboxes(events=[FakeOutput("stdout", "partial")])
        with patch.dict(os.environ, self.approvals, clear=True):
            with patch.object(sx, "_load_sdk", return_value=(
                lambda: FakeRenderAsync(sandboxes),
                lambda **kwargs: SimpleNamespace(**kwargs),
                FakeOutput,
                FakeExit,
            )):
                result = await sx.execute_python("print('partial')")
        self.assertEqual(result["status"], "unknown")
        self.assertTrue(result["cleanup_confirmed"])

    async def test_cleanup_failure_is_never_reported_as_completed(self):
        sandboxes = FakeSandboxes(terminate_error=RuntimeError("not terminated"))
        with patch.dict(os.environ, self.approvals, clear=True):
            with patch.object(sx, "_load_sdk", return_value=(
                lambda: FakeRenderAsync(sandboxes),
                lambda **kwargs: SimpleNamespace(**kwargs),
                FakeOutput,
                FakeExit,
            )):
                result = await sx.execute_python("print('ok')")
        self.assertEqual(result["status"], "cleanup_unconfirmed")
        self.assertFalse(result["cleanup_confirmed"])
        self.assertEqual(result["sandbox_id"], "sbx-test-123")

    async def test_missing_approvals_block_before_sdk_import(self):
        with patch.dict(os.environ, {"RENDER_API_KEY": "key", "RENDER_WORKSPACE_ID": "tea"}, clear=True):
            with patch.object(sx, "_load_sdk", side_effect=AssertionError("SDK must not load")):
                result = await sx.execute_python("print('blocked')")
        self.assertEqual(result["status"], "disabled")


if __name__ == "__main__":
    unittest.main()
