import unittest
from unittest.mock import patch

from greenco_agent_communication import (
    CLONE_AGENT_IDS, CLONE_WRITING_CAPABLE_IDS, CommunicationError, generate_agent_writing,
)


class CloneAgentWritingTests(unittest.TestCase):
    def test_all_specialist_agents_and_system_components_can_use_the_shared_consent_gated_writer(self):
        self.assertEqual(len(CLONE_AGENT_IDS), 11)
        self.assertEqual(len(CLONE_WRITING_CAPABLE_IDS), 15)
        for agent_id in CLONE_WRITING_CAPABLE_IDS:
            with self.subTest(agent_id=agent_id):
                with patch("model_gateway.generate_concierge_reply", return_value={
                    "reply": "A reviewed draft.", "provider": "openai", "model": "test-model",
                    "conversation_persisted": False,
                }) as gateway:
                    result = generate_agent_writing(
                        agent_id, operation="draft", content="Public project description.",
                        data_sensitivity="public", provider_processing_approved=True,
                        model_usage_cost_approved=True,
                    )
                self.assertEqual(result["agent_id"], agent_id)
                self.assertEqual(result["output"], "A reviewed draft.")
                self.assertFalse(result["persisted"])
                self.assertTrue(result["human_review_required"])
                gateway.assert_called_once()

    def test_provider_is_not_called_without_explicit_processing_and_cost_approval(self):
        with patch("model_gateway.generate_concierge_reply") as gateway:
            with self.assertRaises(PermissionError):
                generate_agent_writing(
                    "greenco-librarian", operation="draft", content="Public text.",
                    data_sensitivity="public", provider_processing_approved=True,
                    model_usage_cost_approved=False,
                )
            gateway.assert_not_called()

    def test_sensitive_content_is_never_sent_to_external_provider(self):
        with patch("model_gateway.generate_concierge_reply") as gateway:
            with self.assertRaises(PermissionError):
                generate_agent_writing(
                    "greenco-librarian", operation="summarize", content="Private customer data.",
                    data_sensitivity="sensitive", provider_processing_approved=True,
                    model_usage_cost_approved=True,
                )
            gateway.assert_not_called()

    def test_master_bound_identity_is_rejected(self):
        with patch("model_gateway.generate_concierge_reply") as gateway:
            with self.assertRaises(CommunicationError):
                generate_agent_writing(
                    "greenco-master-control", operation="draft", content="Public text.",
                    data_sensitivity="public", provider_processing_approved=True,
                    model_usage_cost_approved=True,
                )
            gateway.assert_not_called()

    def test_unsupported_operation_is_rejected(self):
        with patch("model_gateway.generate_concierge_reply") as gateway:
            with self.assertRaises(CommunicationError):
                generate_agent_writing(
                    "greenco-librarian", operation="execute_code", content="print(1)",
                    data_sensitivity="public", provider_processing_approved=True,
                    model_usage_cost_approved=True,
                )
            gateway.assert_not_called()

    def test_output_is_explicitly_non_persistent_and_not_executed(self):
        with patch("model_gateway.generate_concierge_reply", return_value={
            "reply": "Summary.", "provider": "openai", "model": "test-model",
        }):
            result = generate_agent_writing(
                "greenco-reasoning-core", operation="summarize", content="Public facts.",
                target_locale="en-GB", data_sensitivity="public",
                provider_processing_approved=True, model_usage_cost_approved=True,
            )
        self.assertEqual(result["target_locale"], "en-GB")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["deployment_performed"])


if __name__ == "__main__":
    unittest.main()
