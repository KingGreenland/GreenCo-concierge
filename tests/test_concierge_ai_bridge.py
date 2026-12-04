import unittest
from contextlib import ExitStack
from unittest.mock import patch

import concierge_ai_bridge


class ConciergeAIBridgeTests(unittest.TestCase):
    def test_program_plan_handoff_calls_program_creation_ai(self):
        with patch("concierge_ai_bridge.create_program_plan") as create:
            create.return_value = type("Plan", (), {"__dataclass_fields__": {}})()
            with patch("concierge_ai_bridge.asdict", return_value={"status": "draft_for_review"}):
                result = concierge_ai_bridge.dispatch_handoff({
                    "handoff_type": "program_plan",
                    "description": "Create a simple public inventory application.",
                })
        self.assertEqual(result["handoff"], "program_creation_ai")
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])

    def test_code_review_handoff_calls_fix_coding_ai(self):
        expected = {"findings": [], "repair_needed": False}
        with ExitStack() as stack:
            stack.enter_context(patch("concierge_ai_bridge.fix_coding_ai.review_source", return_value=review))
            stack.enter_context(patch("concierge_ai_bridge.create_program_plan", return_value=plan))
            stack.enter_context(patch("concierge_ai_bridge.asdict", return_value={"status": "draft_for_review"}))
            result = concierge_ai_bridge.dispatch_handoff({
                "handoff_type": "repair_plan",
                "source": "def broken(:\n",
                "language": "python",
                "title": "Sample program",
                "file_manifest": ["main.py"],
            })
        self.assertEqual(result["handoff"], "fix_coding_ai_to_program_creation_ai")
        self.assertEqual(result["review"], review)
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])

    def test_unknown_handoff_is_rejected(self):
        with self.assertRaises(concierge_ai_bridge.ConciergeHandoffError):
            concierge_ai_bridge.dispatch_handoff({"handoff_type": "execute_arbitrary_code"})


if __name__ == "__main__":
    unittest.main()
