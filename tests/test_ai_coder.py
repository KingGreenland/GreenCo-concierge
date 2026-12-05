import unittest
from unittest.mock import Mock
from greenco_core.coder import CodeProposal, VerificationReport, evaluate_code_proposal
from greenco_core.coder_service import AICoder
from greenco_core.policy import Policy
from greenco_core.sandbox import DockerSandbox, SandboxReport, CommandResult
from greenco_core.providers.openai_compatible import OpenAICompatibleProvider, ProviderConfigurationError
from greenco_core.coder_factory import build_coder_from_environment
from greenco_core.redaction import sanitize_context

class CoderTests(unittest.TestCase):
    def test_context_redacts_sensitive_keys_and_token_patterns(self):
        safe = sanitize_context({"api_key": "secret-value", "nested": ["token=abc123", "sk-" + "a"*24]})
        self.assertEqual(safe["api_key"], "[REDACTED]")
        self.assertIn("[REDACTED]", safe["nested"][0])
        self.assertEqual(safe["nested"][1], "[REDACTED]")

    def test_provider_is_dormant_without_credentials(self):
        provider = OpenAICompatibleProvider(base_url="", api_key="", model="")
        with self.assertRaises(ProviderConfigurationError):
            provider.generate(instructions="x", input_data={})

    def test_non_finite_cost_estimate_is_rejected(self):
        provider = OpenAICompatibleProvider(base_url="https://example.invalid/v1", api_key="unused", model="test")
        coder = AICoder(provider=provider, sandbox=Mock(), policy=Policy())
        with self.assertRaises(ValueError):
            coder.create_proposal(objective="x", repository_context={}, budget_estimate_usd=float("nan"))

    def test_policy_denies_paid_model_before_provider_call(self):
        provider = OpenAICompatibleProvider(base_url="https://example.invalid/v1", api_key="not-used", model="test")
        coder = AICoder(provider=provider, sandbox=Mock(), policy=Policy())
        with self.assertRaises(PermissionError):
            coder.create_proposal(objective="Implement a feature", repository_context={}, budget_estimate_usd=0.0)

    def test_proposal_rejects_secret_paths_and_traversal(self):
        for path in ("../outside.py", "/tmp/a.py", ".env", "config/.env.production", ".git/config"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                CodeProposal("p", "task", {path: "x"}, ("python -m unittest",))

    def test_proposal_rejects_empty_test_commands(self):
        with self.assertRaises(ValueError):
            CodeProposal("p", "task", {"module.py": "x=1"}, ())

    def test_review_gate_requires_all_checks_and_human(self):
        proposal = CodeProposal("p", "task", {"module.py": "x=1"}, ("python -m unittest",))
        failed = VerificationReport(True, False, True, True)
        self.assertFalse(evaluate_code_proposal(proposal, failed, human_review_approved=True).accepted_for_human_review)
        passed = VerificationReport(True, True, True, True, test_exit_codes=(0,))
        decision = evaluate_code_proposal(proposal, passed)
        self.assertFalse(decision.accepted_for_human_review)
        self.assertIn("human", " ".join(decision.reasons))

    def test_sandbox_requires_pinned_image_before_execution(self):
        sandbox = DockerSandbox(image="python:3.12")
        with self.assertRaises(RuntimeError):
            sandbox.verify({"a.py": "print(1)"}, ("python a.py",))

    def test_sandbox_runs_fail_closed_when_docker_is_missing(self):
        sandbox = DockerSandbox(image="python:3.12@sha256:" + "a"*64, docker_binary="/no/such/docker")
        report = sandbox.verify({"a.py": "print(1)"}, ("python a.py",))
        self.assertFalse(report.isolated)
        self.assertFalse(report.tests_passed)
        self.assertEqual(report.test_results[0].exit_code, 127)
        self.assertTrue(report.security_passed)
        self.assertTrue(report.dependencies_passed)

    def test_static_scan_blocks_dangerous_import(self):
        sandbox = DockerSandbox(image="python:3.12@sha256:" + "a"*64, docker_binary="/no/such/docker")
        report = sandbox.verify({"a.py": "import subprocess"}, ("python a.py",))
        self.assertFalse(report.security_passed)

    def test_dependency_changes_require_independent_review(self):
        sandbox = DockerSandbox(image="python:3.12@sha256:" + "a"*64, docker_binary="/no/such/docker")
        report = sandbox.verify({"a.py": "VALUE=1"}, ("python a.py",), dependency_changes=("some-lib>=1",))
        self.assertFalse(report.dependencies_passed)

    def test_environment_factory_defaults_to_no_paid_calls(self):
        import os
        for key in ("GREENCO_MODEL_PAID_ENABLED", "GREENCO_MODEL_MAX_COST_USD"):
            os.environ.pop(key, None)
        coder = build_coder_from_environment()
        self.assertFalse(coder.policy.paid_providers_enabled)
        self.assertEqual(coder.policy.max_task_cost_usd, 0.0)

    def test_factory_can_enable_no_cost_compatible_provider(self):
        import os
        os.environ["GREENCO_MODEL_PROVIDER_PAID"] = "false"
        try:
            coder = build_coder_from_environment()
            self.assertFalse(coder.provider.capabilities.paid)
            self.assertFalse(coder.policy.paid_providers_enabled)
        finally:
            os.environ.pop("GREENCO_MODEL_PROVIDER_PAID", None)

    def test_factory_rejects_non_finite_cost_ceiling(self):
        import os
        os.environ["GREENCO_MODEL_MAX_COST_USD"] = "nan"
        try:
            with self.assertRaises(ValueError):
                build_coder_from_environment()
        finally:
            os.environ.pop("GREENCO_MODEL_MAX_COST_USD", None)

    def test_paid_factory_requires_explicit_positive_ceiling(self):
        import os
        os.environ["GREENCO_MODEL_PAID_ENABLED"] = "true"
        os.environ["GREENCO_MODEL_MAX_COST_USD"] = "0"
        try:
            with self.assertRaises(ValueError):
                build_coder_from_environment()
        finally:
            os.environ.pop("GREENCO_MODEL_PAID_ENABLED", None)
            os.environ.pop("GREENCO_MODEL_MAX_COST_USD", None)


    def test_full_build_workflow_returns_reviewable_report(self):
        provider = Mock()
        from types import SimpleNamespace
        provider.capabilities = SimpleNamespace(paid=False)
        provider.generate.return_value = {"objective":"Create module","files":{"src/new.py":"VALUE=1"},
                                          "test_commands":["python -m unittest"],"risk":"low"}
        sandbox = Mock()
        sandbox.verify.return_value = SandboxReport(
            True,
            (CommandResult(("python", "-m", "unittest"), 0, "OK"),),
            CommandResult(("security",), 0, "clean"),
            CommandResult(("dependency-review",), 0, "no dependency changes"))
        coder = AICoder(provider=provider, sandbox=sandbox, policy=Policy())
        result = coder.build(objective="Create module", repository_context={})
        self.assertTrue(result.verification.isolated_execution)
        self.assertTrue(result.verification.tests_passed)
        self.assertFalse(result.decision.accepted_for_human_review)
        sandbox.verify.assert_called_once()

    def test_provider_response_contract_builds_proposal(self):
        provider = Mock()
        from types import SimpleNamespace
        provider.capabilities = SimpleNamespace(paid=False)
        provider.generate.return_value = {"objective":"Create module","files":{"src/new.py":"VALUE=1"},
                                          "test_commands":["python -m unittest"],"risk":"low"}
        coder = AICoder(provider=provider, sandbox=Mock(), policy=Policy())
        proposal = coder.create_proposal(objective="Create module", repository_context={})
        self.assertEqual(proposal.files["src/new.py"], "VALUE=1")
        provider.generate.assert_called_once()

if __name__ == "__main__":
    unittest.main()
