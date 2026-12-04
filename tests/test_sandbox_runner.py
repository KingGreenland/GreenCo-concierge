import os
import sys
import types
import unittest
from unittest.mock import patch

import sandbox_runner as sr


def approved_config(**overrides):
    values = dict(
        enabled=True, provider_approved=True, spend_approved=True, worker_enabled=True,
        api_key="render-secret", workspace_id="tea-dc82m7mtlv9c73c8utug",
        group_id="sandbox-group-12345678", image_id="sbb-cph1rs3idesc73a2b2mg",
        plan="1c-2g", runtime_timeout_seconds=300,
        command_timeout_seconds=120, max_output_bytes=4096, max_concurrent_sandboxes=1,
    )
    values.update(overrides)
    return sr.SandboxConfig(**values)


class SandboxRunnerTests(unittest.TestCase):
    def test_default_configuration_is_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(sr.capability_status()["enabled"])
            with self.assertRaises(sr.SandboxDisabled):
                sr.validate_config(sr.load_config())

    def test_web_capability_check_does_not_require_render_api_key(self):
        env = {
            "CODE_SANDBOX_ENABLED": "true",
            "CODE_SANDBOX_PROVIDER_APPROVED": "true",
            "CODE_SANDBOX_SPEND_APPROVED": "true",
            "CODE_SANDBOX_WORKER_ENABLED": "true",
            "RENDER_WORKSPACE_ID": "tea-dc82m7mtlv9c73c8utug",
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-12345678",
            "RENDER_SANDBOX_IMAGE_ID": "sbb-cph1rs3idesc73a2b2mg",
            "RENDER_SANDBOX_PLAN": "1c-2g",
        }
        with patch.dict(os.environ, env, clear=True):
            self.assertTrue(sr.capability_status()["enabled"])
            with self.assertRaises(sr.SandboxDisabled):
                sr.validate_config(sr.load_config(), require_api_key=True)
            self.assertTrue(sr.validate_config(sr.load_config(), require_api_key=False))

    def test_requires_four_gates_and_explicit_resources(self):
        with self.assertRaises(sr.SandboxDisabled):
            sr.validate_config(approved_config(spend_approved=False))
        with self.assertRaises(sr.SandboxDisabled):
            sr.validate_config(approved_config(worker_enabled=False))
        with self.assertRaises(sr.SandboxDisabled):
            sr.validate_config(approved_config(group_id=""))
        with self.assertRaises(sr.SandboxDisabled):
            sr.validate_config(approved_config(image_id=""))
        with self.assertRaises(sr.SandboxDisabled):
            sr.validate_config(approved_config(plan="unapproved-plan"))

    def test_python_syntax_manifest_is_bounded_and_validated(self):
        files = sr.validate_manifest("python_syntax", [
            {"path": "main.py", "content": "print('hello')\n"},
            {"path": "README.md", "content": "Example\n"},
        ])
        self.assertEqual(len(files), 2)
        self.assertEqual(sr._command("python_syntax", 60),
                         "cd /workspace && timeout -k 2 60s python -I -m py_compile main.py")

    def test_rejects_path_traversal_hidden_files_duplicates_and_shell_commands(self):
        invalid = [
            [{"path": "../main.py", "content": "print(1)"}],
            [{"path": ".env", "content": "secret"}],
            [{"path": "main.py", "content": "print(1)"}, {"path": "main.py", "content": "print(2)"}],
            [{"path": "main.sh", "content": "echo unsafe"}],
        ]
        for files in invalid:
            with self.subTest(files=files), self.assertRaises(sr.SandboxInputError):
                sr.validate_manifest("python_syntax", files)
        with self.assertRaises(sr.SandboxInputError):
            sr.validate_manifest("python_syntax; rm -rf /", [{"path": "main.py", "content": "x"}])

    def test_requires_test_files_for_test_jobs(self):
        with self.assertRaises(sr.SandboxInputError):
            sr.validate_manifest("python_unittest", [{"path": "main.py", "content": "pass"}])
        with self.assertRaises(sr.SandboxInputError):
            sr.validate_manifest("node_tests", [{"path": "main.js", "content": "console.log(1)"}])
        self.assertEqual(
            sr.validate_manifest("python_unittest", [
                {"path": "main.py", "content": "def add(a,b): return a+b"},
                {"path": "tests/test_main.py", "content": "import unittest"},
            ])[1]["path"],
            "tests/test_main.py",
        )

    def test_enforces_per_file_and_total_bundle_limits(self):
        with self.assertRaises(sr.SandboxInputError):
            sr.validate_manifest("python_syntax", [
                {"path": "main.py", "content": "x" * (sr.MAX_FILE_BYTES + 1)}
            ])
        with self.assertRaises(sr.SandboxInputError):
            sr.validate_manifest("python_syntax", [
                {"path": "main.py", "content": "x" * sr.MAX_FILE_BYTES},
                {"path": "notes.txt", "content": "y" * sr.MAX_FILE_BYTES},
                {"path": "more.txt", "content": "z" * sr.MAX_FILE_BYTES},
                {"path": "extra.txt", "content": "q" * sr.MAX_FILE_BYTES},
                {"path": "fifth.txt", "content": "r" * 1},
            ])

    def test_render_execution_uses_deny_all_network_no_secrets_and_terminates(self):
        calls = {}

        class FakeNetworkPolicy:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)

        class FakeSandboxes:
            def create(self, **kwargs):
                calls["create"] = kwargs
                return types.SimpleNamespace(id="sbx-test", status="running")
            def copy_to(self, *args, **kwargs):
                calls["copy_to"] = (args, kwargs)
            def exec(self, sandbox_id, command, **kwargs):
                calls["command"] = command
                return iter([
                    types.SimpleNamespace(stream="stdout", data="compiled\n"),
                    types.SimpleNamespace(exit_code=0),
                ])
            def terminate(self, sandbox_id, **kwargs):
                calls["terminated"] = sandbox_id

        class FakeRender:
            def __init__(self, **kwargs):
                calls["client"] = kwargs
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.Render = FakeRender
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.NetworkPolicy = FakeNetworkPolicy
        with patch.object(sr, "load_config", return_value=approved_config()), \
             patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            result = sr.run_code_job({
                "job_id": "12345678-1234-4234-8234-123456789012",
                "job_type": "python_syntax",
                "files": [{"path": "main.py", "content": "print('hello')\n"}],
            })
        self.assertTrue(result["passed"])
        self.assertEqual(result["sandbox_id"], "sbx-test")
        self.assertEqual(calls["create"]["network_policy"].type, "deny-all")
        self.assertEqual(calls["create"]["plan"], "1c-2g")
        self.assertEqual(calls["create"]["sandbox_group_id"], "sandbox-group-12345678")
        self.assertEqual(calls["create"]["image"], "sbb-cph1rs3idesc73a2b2mg")
        self.assertNotIn("env", calls["create"])
        self.assertNotIn("render-secret", str(calls["copy_to"]))
        self.assertEqual(calls["terminated"], "sbx-test")
        self.assertIn("python -I -m py_compile", calls["command"])

    def test_cleanup_failure_marks_job_failed_and_preserves_sandbox_id(self):
        class FakeNetworkPolicy:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)

        class FakeSandboxes:
            def create(self, **kwargs):
                return types.SimpleNamespace(id="sbx-cleanup", status="running")
            def copy_to(self, *args, **kwargs):
                pass
            def exec(self, *args, **kwargs):
                return iter([types.SimpleNamespace(exit_code=0)])
            def terminate(self, sandbox_id, **kwargs):
                raise RuntimeError("cleanup unavailable")

        class FakeRender:
            def __init__(self, **kwargs):
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.Render = FakeRender
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.NetworkPolicy = FakeNetworkPolicy
        with patch.object(sr, "load_config", return_value=approved_config()), \
             patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            with self.assertRaises(sr.SandboxExecutionError) as raised:
                sr.run_code_job({
                    "job_type": "python_syntax",
                    "files": [{"path": "main.py", "content": "print('hello')"}],
                })
        self.assertEqual(raised.exception.code, "sandbox_cleanup_failed")
        self.assertEqual(raised.exception.sandbox_id, "sbx-cleanup")

    def test_output_limit_terminates_sandbox(self):
        calls = {"terminated": False}

        class FakeNetworkPolicy:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)

        class FakeSandboxes:
            def create(self, **kwargs):
                return types.SimpleNamespace(id="sbx-output", status="running")
            def copy_to(self, *args, **kwargs):
                pass
            def exec(self, *args, **kwargs):
                return iter([types.SimpleNamespace(stream="stdout", data="x" * 2048)])
            def terminate(self, sandbox_id, **kwargs):
                calls["terminated"] = True

        class FakeRender:
            def __init__(self, **kwargs):
                self.sandboxes = FakeSandboxes()

        render_module = types.ModuleType("render")
        render_module.Render = FakeRender
        sandbox_module = types.ModuleType("render.sandbox")
        sandbox_module.NetworkPolicy = FakeNetworkPolicy
        with patch.object(sr, "load_config", return_value=approved_config(max_output_bytes=1024)), \
             patch.dict(sys.modules, {"render": render_module, "render.sandbox": sandbox_module}):
            with self.assertRaises(sr.SandboxExecutionError) as raised:
                sr.run_code_job({
                    "job_type": "python_syntax",
                    "files": [{"path": "main.py", "content": "print('hello')"}],
                })
        self.assertEqual(raised.exception.code, "sandbox_output_limit")
        self.assertTrue(calls["terminated"])


if __name__ == "__main__":
    unittest.main()
