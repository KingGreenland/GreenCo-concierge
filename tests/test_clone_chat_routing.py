import os
import unittest
from unittest.mock import patch

import greenco_clone_control


class CloneChatRoutingTests(unittest.TestCase):
    def test_long_build_request_is_routed_with_queue_safe_objective(self):
        message = "Create a program " + ("with a useful feature " * 30)
        captured = {}

        def capture(payload):
            captured.update(payload)
            return {"status": "queued_for_owner_review", "queued": True,
                    "execution_performed": False}

        response = {
            "understanding": {"intent": "program"},
            "intelligence_blend": {
                "companion_reasoning": {"goal": "create a program", "status": "reasoned"}
            },
        }
        with patch.dict(os.environ, {"GREENCO_CLONE_COORDINATOR_WORKER_ENABLED": "true"}), \
             patch.object(greenco_clone_control, "submit_coordinated_work_order",
                          side_effect=capture):
            result = greenco_clone_control.coordinate_chat(message, response=response)

        self.assertEqual(len(captured["objective"]), 500)
        self.assertEqual(captured["payload"]["request"]["description"], message.strip()[:1800])
        self.assertEqual(result["dispatch_status"], "queued_for_owner_review")
        self.assertTrue(result["assignment_dispatch_enabled"])
        self.assertFalse(result["master_control_invoked"])
        self.assertFalse(result["master_concierge_connected"])

    def test_short_build_request_keeps_full_objective(self):
        message = "Create a small inventory program."
        captured = {}
        response = {
            "understanding": {"intent": "program"},
            "intelligence_blend": {
                "companion_reasoning": {"goal": "create a program", "status": "reasoned"}
            },
        }
        with patch.object(greenco_clone_control, "submit_coordinated_work_order",
                          side_effect=lambda payload: captured.update(payload) or {"status": "queued_for_owner_review"}):
            greenco_clone_control.coordinate_chat(message, response=response)
        self.assertEqual(captured["objective"], message)


if __name__ == "__main__":
    unittest.main()
