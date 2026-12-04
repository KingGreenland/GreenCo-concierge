import unittest
from unittest.mock import patch

import ip_guard_service


class IndependentReviewerConfigurationTests(unittest.TestCase):
    def test_model_must_be_explicitly_configured(self):
        with patch.multiple(
            ip_guard_service,
            IP_GUARD_USAGE_ENABLED=True,
            OPENAI_API_KEY="test-key",
            OPENAI_MODEL="",
        ):
            with self.assertRaisesRegex(RuntimeError, "OPENAI_MODEL is not configured"):
                ip_guard_service.run_model_review({})

    def test_api_key_must_be_configured(self):
        with patch.multiple(
            ip_guard_service,
            IP_GUARD_USAGE_ENABLED=True,
            OPENAI_API_KEY="",
            OPENAI_MODEL="verified-test-model",
        ):
            with self.assertRaisesRegex(RuntimeError, "OPENAI_API_KEY is not configured"):
                ip_guard_service.run_model_review({})

    def test_worker_readiness_requires_all_five_runtime_dependencies(self):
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
                values[missing] = "" if missing != "IP_GUARD_USAGE_ENABLED" else False
                with patch.multiple(ip_guard_service, **values):
                    self.assertFalse(ip_guard_service.runtime_configuration_ready())

    def test_worker_requires_explicit_model_usage_cost_approval(self):
        with patch.multiple(
            ip_guard_service,
            MAIN_SERVICE_URL="https://greenco.example",
            IP_GUARD_TOKEN="test-token",
            OPENAI_API_KEY="test-key",
            OPENAI_MODEL="verified-test-model",
            IP_GUARD_USAGE_ENABLED=False,
        ):
            self.assertFalse(ip_guard_service.runtime_configuration_ready())
            with self.assertRaisesRegex(RuntimeError, "must be explicitly approved"):
                ip_guard_service.run_model_review({})

    def test_main_service_url_must_use_https(self):
        with patch.multiple(
            ip_guard_service,
            MAIN_SERVICE_URL="http://greenco.example",
            IP_GUARD_TOKEN="test-token",
            OPENAI_API_KEY="test-key",
            OPENAI_MODEL="verified-test-model",
            IP_GUARD_USAGE_ENABLED=True,
        ):
            self.assertFalse(ip_guard_service.runtime_configuration_ready())

    def test_complete_for_model_requires_literal_booleans_and_matching_rights_route(self):
        case = {
            "product_id": "GC-1",
            "product_name": "Synthetic Product",
            "patent_search_status": "completed",
            "protection_package_presented": True,
            "rights_status": "filed",
            "protection_route": "patent_application",
            "rights_evidence_ref": "evidence-1",
            "ownership_verified": True,
            "confidentiality_reviewed": True,
            "public_disclosure_reviewed": True,
            "freedom_to_operate_status": "reviewed",
            "counsel_review_ref": "counsel-1",
            "implementation_verified": True,
            "owner_approval": True,
            "jurisdictions": ["US"],
        }
        self.assertTrue(ip_guard_service.complete_for_model(case))
        case["owner_approval"] = "true"
        self.assertFalse(ip_guard_service.complete_for_model(case))
        case["owner_approval"] = True
        case["protection_route"] = "patent_license"
        self.assertFalse(ip_guard_service.complete_for_model(case))
        self.assertFalse(ip_guard_service.complete_for_model([]))


if __name__ == "__main__":
    unittest.main()
