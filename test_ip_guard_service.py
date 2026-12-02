import unittest
from unittest.mock import patch

import ip_guard_service


class IndependentReviewerConfigurationTests(unittest.TestCase):
    def test_model_must_be_explicitly_configured(self):
        with patch.object(ip_guard_service, "OPENAI_API_KEY", "test-key"):
            with patch.object(ip_guard_service, "OPENAI_MODEL", ""):
                with self.assertRaisesRegex(RuntimeError, "OPENAI_MODEL is not configured"):
                    ip_guard_service.run_model_review({})

    def test_api_key_must_be_configured(self):
        with patch.object(ip_guard_service, "OPENAI_API_KEY", ""):
            with patch.object(ip_guard_service, "OPENAI_MODEL", "verified-test-model"):
                with self.assertRaisesRegex(RuntimeError, "OPENAI_API_KEY is not configured"):
                    ip_guard_service.run_model_review({})
