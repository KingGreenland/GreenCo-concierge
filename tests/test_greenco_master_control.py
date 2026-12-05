import unittest
from unittest.mock import patch

import greenco_conversation_ai as ai
import greenco_master_control


class MasterControlTests(unittest.TestCase):
    def test_control_layer_returns_advisory_package_without_execution_authority(self):
        package = {
            "package_id": "test-package",
            "integrity_sha256": "a" * 64,
            "status": "ready_with_gaps",
            "executive_brief": {"source_count": 2},
            "conversation_ai_access": {"enabled": True, "shared_context_turns": 2},
        }
        with patch("concierge_coordination_ai.build_chat_package", return_value=package):
            result = greenco_master_control.coordinate_chat(
                "Investigate a chat issue",
                [{"role": "user", "content": "It stopped responding"}],
            )
        self.assertEqual(result["master_controls"]["final_response_owner"], "master_concierge")
        self.assertTrue(result["master_controls"]["coordinator_is_advisory"])
        self.assertFalse(result["master_controls"]["specialist_execution"])
        self.assertFalse(result["master_controls"]["external_actions"])
        # The coordinator counts both the supplied prior turn and the current request.\n        self.assertEqual(result["conversation_ai_access"]["shared_context_turns"], 2)

    def test_public_concierge_response_survives_coordinator_failure(self):
        with patch("greenco_master_control.coordinate_chat", side_effect=RuntimeError("coordinator unavailable")):
            result = ai.respond("hello GreenCo")
        self.assertIn("message", result)
        self.assertEqual(result["understanding"]["intent"], "greeting")
        self.assertEqual(result["master_control"]["status"], "degraded")
        self.assertEqual(result["master_control"]["fallback"], "baseline_response_preserved")

    def test_public_concierge_includes_master_control_consultation(self):
        with patch("greenco_master_control.coordinate_chat", return_value={
            "status": "ready_with_gaps",
            "master_controls": {"final_response_owner": "master_concierge"},
        }) as control:
            result = ai.respond("Please investigate the service failure")
        control.assert_called_once()
        self.assertEqual(result["master_control"]["status"], "ready_with_gaps")
        self.assertEqual(result["message"] and result["master_control"]["master_controls"]["final_response_owner"],
                         "master_concierge")


if __name__ == "__main__":
    unittest.main()
