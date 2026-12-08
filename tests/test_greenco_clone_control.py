"""Regression tests for the clone-owned Concierge control plane."""
import unittest
from unittest.mock import patch

import greenco_clone_control


class CloneControlTests(unittest.TestCase):
    @patch("greenco_reasoning_core.analyze", return_value={
        "status": "reasoned",
        "goal": "Build a testable component",
        "plan": ["Define", "Implement", "Test"],
        "actions": [],
        "execution_performed": False,
    })
    def test_clone_control_owns_advisory_chat_without_master_authority(self, analyze):
        result = greenco_clone_control.coordinate_chat(
            "Build a testable component", conversation=[]
        )
        self.assertEqual(result["status"], "advisory_plan_only")
        self.assertEqual(result["final_response_owner"], "greenco-concierge-evolution-test")
        self.assertTrue(result["coordinator_available"])
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["master_concierge_connected"])
        self.assertFalse(result["authority_granted"])
        self.assertTrue(result["human_owner_retains_final_authority"])
        self.assertFalse(result["assignment_dispatch_enabled"])
        self.assertEqual(result["actions"], [])
        analyze.assert_called_once()

    @patch("greenco_reasoning_core.analyze", side_effect=RuntimeError("synthetic failure"))
    def test_reasoning_failure_degrades_without_losing_clone_ownership(self, analyze):
        result = greenco_clone_control.coordinate_chat("Please review this task")
        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["final_response_owner"], "greenco-concierge-evolution-test")
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["master_concierge_connected"])
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["assignment_dispatch_enabled"])

    def test_invalid_input_fails_closed(self):
        result = greenco_clone_control.coordinate_chat("")
        self.assertEqual(result["status"], "invalid")
        self.assertEqual(result["final_response_owner"], "greenco-concierge-evolution-test")
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["authority_granted"])
        self.assertEqual(result["actions"], [])

    @patch.dict("os.environ", {"GREENCO_CLONE_COORDINATOR_WORKER_ENABLED": "true"})
    @patch("greenco_reasoning_core.analyze", return_value={"status": "reasoned", "actions": []})
    def test_worker_flag_does_not_claim_runtime_verification(self, analyze):
        result = greenco_clone_control.coordinate_chat("Review the next assignment")
        self.assertTrue(result["worker_activation_configured"])
        self.assertFalse(result["assignment_dispatch_enabled"])
        self.assertEqual(result["dispatch_status"], "pending_runtime_verification")


if __name__ == "__main__":
    unittest.main()
