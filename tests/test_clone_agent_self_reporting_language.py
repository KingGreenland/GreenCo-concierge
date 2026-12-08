import os
import unittest
from unittest.mock import patch

import greenco_ai_self_reporting as reporting
from greenco_agent_communication import CLONE_AGENT_IDS


class CloneSelfReportingLanguageTests(unittest.TestCase):
    def test_all_clone_agents_get_plain_language_report_fields(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            for agent_id in CLONE_AGENT_IDS:
                result = reporting._clone_human_report_fields(
                    agent_id,
                    operational_state="busy",
                    current_activity="Completed a bounded language-reference review.",
                    evidence="The reviewed internal guide and its tests are present in the feature branch.",
                )
                self.assertIsNotNone(result)
                self.assertIn("Outcome:", result["human_readable_note"])
                self.assertIn("Evidence:", result["human_readable_note"])
                self.assertIn("Next step:", result["human_readable_note"])
                self.assertEqual(result["evolution_notes"], result["human_readable_note"])
                self.assertLessEqual(len(result["evolution_notes"]), 500)
                self.assertLessEqual(len(result["current_activity"]), 500)
                self.assertLessEqual(len(result["evidence"]), 240)

    def test_code_fenced_report_is_replaced_with_readable_summary(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            result = reporting._clone_human_report_fields(
                "greenco-fix-coding-ai",
                operational_state="busy",
                current_activity="```python\nprint('status')\n```",
                evidence="```json\n{}\n```",
            )
        self.assertIn("readable summary is required", result["human_readable_note"])
        self.assertNotIn("```", result["evolution_notes"])
        self.assertNotIn("```", result["current_activity"])
        self.assertNotIn("```", result["evidence"])

    def test_master_bound_agents_are_not_reformatted_as_clone_agents(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            result = reporting._clone_human_report_fields(
                "greenco-master-control",
                operational_state="idle",
                current_activity="Master activity",
                evidence="Master evidence",
            )
        self.assertIsNone(result)

    def test_non_clone_environment_is_unchanged(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "another-service"}):
            result = reporting._clone_human_report_fields(
                "greenco-librarian",
                operational_state="idle",
                current_activity="A normal report",
                evidence="Normal evidence",
            )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
