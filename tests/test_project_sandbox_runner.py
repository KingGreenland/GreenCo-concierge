import io
import os
import sys
import types
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import sandbox_runner


class ProjectSandboxRunnerTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            "greenco_tool.py": "def greeting():\n    return 'hello'\n",
            "tests/test_greenco_tool.py": "import unittest\nfrom greenco_tool import greeting\n\nclass GreetingTests(unittest.TestCase):\n    def test_greeting(self):\n        self.assertEqual(greeting(), 'hello')\n",
        }

    def test_project_validation_rejects_traversal(self):
        with self.assertRaises(sandbox_runner.SandboxExecutionError):
            sandbox_runner._validate_project_files({"../escape.py": "print('no')\n", "tests/test_x.py": "pass\n"})

    def test_project_validation_requires_regression_tests(self):
        with self.assertRaises(sandbox_runner.SandboxExecutionError):
            sandbox_runner._validate_project_files({"main.py": "print('hello')\n"})

    def test_project_validation_rejects_unsupported_file_types(self):
        with self.assertRaises(sandbox_runner.SandboxExecutionError):
            sandbox_runner._validate_project_files({
                "main.py": "print('hello')\n",
                "payload.exe": "not allowed",
                "tests/test_main.py": "pass\n",
            })

    def test_project_execution_requires_per_run_owner_approval(self):
        with patch.object(sandbox_runner, "status", return_value={"enabled": True}):
            with self.assertRaises(PermissionError):
                sandbox_runner.execute_project(self.files, owner_approved=False)

    def test_project_execution_is_disabled_without_server_configuration(self):
        with patch.object(sandbox_runner, "status", return_value={"enabled": False}):
            with self.assertRaises(sandbox_runner.SandboxUnavailable):
                sandbox_runner.execute_project(self.files, owner_approved=True)

    def test_project_runs_compile_and_regression_suite_in_deny_all_sandbox(self):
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
                return SimpleNamespace(id="sbx-project")

            async def wait_until_running(self, sandbox_id, timeout_seconds):
                calls["wait"] = (sandbox_id, timeout_seconds)

            async def copy_to(self, sandbox_id, local_path, remote_path):
                calls["remote_path"] = remote_path
                calls["archive"] = Path(local_path).read_bytes()

            async def exec(self, sandbox_id, command):
                calls["command"] = command
                yield FakeOutput("Ran 1 test successfully\n")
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
             patch.dict(os.environ, {"RENDER_SANDBOX_GROUP_ID": "sg_test"}, clear=False), \
             patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            result = sandbox_runner.execute_project(
                self.files, owner_approved=True,
                on_created=lambda sandbox_id: calls.update(persisted=sandbox_id),
            )

        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["network_policy"], "deny-all")
        self.assertFalse(result["guest_received_render_api_key"])
        self.assertEqual(result["deployment"], "disabled")
        self.assertEqual(calls["create"]["network_policy"].type, "deny-all")
        self.assertEqual(calls["remote_path"], "/tmp/greenco-project.zip")
        archive = zipfile.ZipFile(io.BytesIO(calls["archive"]))
        self.assertEqual(set(archive.namelist()), set(self.files))
        self.assertIn("compileall", calls["command"])
        self.assertIn("unittest", calls["command"])
        self.assertIn("timeout -k 2", calls["command"])
        self.assertEqual(calls["terminated"], "sbx-project")
        self.assertEqual(calls["persisted"], "sbx-project")


if __name__ == "__main__":
    unittest.main()
