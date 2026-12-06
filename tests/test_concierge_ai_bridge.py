import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import concierge_ai_bridge


class ConciergeAIBridgeTests(unittest.TestCase):
    def test_program_plan_handoff_calls_program_creation_ai(self):
        with ExitStack() as stack:
            create = stack.enter_context(patch(
                "concierge_ai_bridge.create_program_plan",
                return_value=SimpleNamespace(),
            ))
            stack.enter_context(patch(
                "concierge_ai_bridge.asdict",
                return_value={"status": "draft_for_review"},
            ))
            result = concierge_ai_bridge.dispatch_handoff({
                "handoff_type": "program_plan",
                "description": "Create a simple public inventory application.",
            })
        create.assert_called_once()
        self.assertEqual(result["handoff"], "program_creation_ai")
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])

    def test_program_generate_handoff_calls_supervised_program_creator(self):
        expected = {
            "kind": "greenco_program_source_artifact",
            "status": "generated_for_review",
            "source_written": False,
            "execution_enabled": False,
            "deployment_enabled": False,
        }
        with patch("concierge_ai_bridge.generate_program_source", return_value=expected) as generate:
            result = concierge_ai_bridge.dispatch_handoff({
                "handoff_type": "program_generate",
                "title": "Safe tool",
                "description": "Create a small safe Python helper.",
                "data_sensitivity": "public",
                "provider_processing_approved": True,
                "model_usage_cost_approved": True,
            })
        generate.assert_called_once()
        self.assertEqual(result["handoff"], "program_creation_ai")
        self.assertEqual(result["result"], expected)
        self.assertFalse(result["source_written"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])

    def test_code_review_handoff_calls_fix_coding_ai(self):
        expected = {"findings": [], "repair_needed": False}
        with patch(
            "concierge_ai_bridge.fix_coding_ai.review_source",
            return_value=expected,
        ) as review:
            result = concierge_ai_bridge.dispatch_handoff({
                "handoff_type": "code_review",
                "source": "print('hello')\\n",
                "language": "python",
                "file_manifest": ["main.py"],
            })
        review.assert_called_once()
        self.assertEqual(result["handoff"], "fix_coding_ai")
        self.assertEqual(result["result"], expected)
        self.assertFalse(result["source_written"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])

    def test_repair_plan_chains_fix_coding_and_program_creation_ai(self):
        review_result = {
            "findings": [{"code": "PYTHON_SYNTAX_ERROR", "message": "Syntax error"}]
        }
        with ExitStack() as stack:
            review = stack.enter_context(patch(
                "concierge_ai_bridge.fix_coding_ai.review_source",
                return_value=review_result,
            ))
            create = stack.enter_context(patch(
                "concierge_ai_bridge.create_program_plan",
                return_value=SimpleNamespace(),
            ))
            stack.enter_context(patch(
                "concierge_ai_bridge.asdict",
                return_value={"status": "draft_for_review"},
            ))
            result = concierge_ai_bridge.dispatch_handoff({
                "handoff_type": "repair_plan",
                "source": "def broken(:\\n",
                "language": "python",
                "title": "Sample program",
                "file_manifest": ["main.py"],
            })
        review.assert_called_once()
        create.assert_called_once()
        self.assertEqual(result["handoff"], "fix_coding_ai_to_program_creation_ai")
        self.assertEqual(result["review"], review_result)
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])

    def test_unknown_handoff_is_rejected(self):
        with self.assertRaises(concierge_ai_bridge.ConciergeHandoffError):
            concierge_ai_bridge.dispatch_handoff({
                "handoff_type": "execute_arbitrary_code"
            })


if __name__ == "__main__":
    unittest.main()
