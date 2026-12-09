import unittest
from unittest.mock import patch

import greenco_clone_control


class CloneControlSelfReportTests(unittest.TestCase):
    @patch("greenco_ai_self_reporting.submit", return_value={"status": "queued", "ai_id": "greenco-clone-control"})
    def test_clone_control_uses_a_supported_operational_state(self, submit):
        result = greenco_clone_control.self_report()
        self.assertEqual(result["status"], "queued")
        self.assertEqual(submit.call_args.args[0], "greenco-clone-control")
        self.assertEqual(submit.call_args.kwargs["operational_state"], "active")
        self.assertEqual(
            submit.call_args.kwargs["registration"]["ai_id"],
            "greenco-clone-control",
        )


if __name__ == "__main__":
    unittest.main()
