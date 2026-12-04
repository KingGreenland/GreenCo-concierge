import unittest
from unittest.mock import patch

import ip_guard_service


class IndependentReviewerConfigurationTests(unittest.TestCase):
    def test_model_must_be_explicitly_configured(self):
        with patch.object(ip_guard_service, "IP_GUARD_USAGE_ENABLED", True):
            with patch.object(ip_guard_service, "OPENAI_API_KEY", "test-key"):
                with patch.object(ip_guard_service, "OPENAI_MODEL", ""):
                with self.assertRaisesRegex(RuntimeError, "OPENAI_MODEL is not configured"):
                        ip_guard_service.run_model_review({})

    def test_api_key_must_be_configured(self):
        with patch.object(ip_guard_service, "IP_GUARD_USAGE_ENABLED", True):
            with patch.object(ip_guard_service, "OPENAI_API_KEY", ""):
                with patch.object(ip_guard_service, "OPENAI_MODEL", "verified-test-model"):
                with self.assertRaisesRegex(RuntimeError, "OPENAI_API_KEY is not configured"):
                        ip_guard_service.run_model_review({})


    def test_worker_readiness_requires_all_four_runtime_dependencies(self):
        with patch.multiple(
            ip_guard_service,
            MAIN_SERVICE_URL="https://greenco.example",
            IP_GUARD_TOKEN="test-token",
            OPENAI_API_KEY="test-key",
            OPENAI_MODEL="verified-test-model",
            IP_GUARD_USAGE_ENABLED=True,
        ):
            self.assertTrue(ip_guard_service.runtime_configuration_ready())

    def test_worker_not_ready_when_any_dependency_is_missing(self):
        valid = {
            "MAIN_SERVICE_URL": "https://greenco.example",
            "IP_GUARD_TOKEN": "test-token",
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "verified-test-model",
            "IP_GUARD_USAGE_ENABLED": True,
        }
        for missing in valid:
            with self.subTest(missing=missing):
                values = dict(valid)
                values[missing] = ""
                with patch.multiple(ip_guard_service, **values):
                    self.assertFalse(ip_guard_service.runtime_configuration_ready())
