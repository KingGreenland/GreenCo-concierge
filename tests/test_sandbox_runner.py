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
            "GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED": "true",
        }
        if group_id is not None:
            env["RENDER_SANDBOX_GROUP_ID"] = group_id
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"):
            return sandbox_runner.status()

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


    def test_external_provider_approval_is_separate_from_sandbox_configuration(self):
        env = {
            "RENDER_API_KEY": "test-key",
            "RENDER_WORKSPACE_ID": "test-workspace",
            "RENDER_SANDBOX_GROUP_ID": "sandbox-group-1",
            "PROGRAM_SANDBOX_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            sandbox_runner.importlib.util, "find_spec", return_value=object()
        ), patch.object(sandbox_runner.metadata, "version", return_value="1.13.0"):
            result = sandbox_runner.status()
        self.assertTrue(result["configured"])
        self.assertFalse(result["external_provider_processing_approved_by_owner"])
        self.assertFalse(result["enabled"])
        self.assertFalse(result["execution_enabled"])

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


if __name__ == "__main__":
    unittest.main()
