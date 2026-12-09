import os
import unittest
from unittest.mock import patch

import greenco_ai_self_reporting as reporting
import greenco_operational_log as operational_log
from greenco_agent_communication import CLONE_AGENT_IDS


class CloneSelfReportingLanguageTests(unittest.TestCase):
    def test_all_clone_agents_get_plain_language_report_fields(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": "greenco-concierge-evolution-test"}):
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
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": "greenco-concierge-evolution-test"}):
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
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": "greenco-concierge-evolution-test"}):
            result = reporting._clone_human_report_fields(
                "greenco-master-control",
                operational_state="idle",
                current_activity="Master activity",
                evidence="Master evidence",
            )
        self.assertIsNone(result)

    def test_operational_event_is_written_only_to_verified_clone_agent_stream(self):
        agent_id = sorted(CLONE_AGENT_IDS)[0]
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": "greenco-concierge-evolution-test"}), \
             patch.object(operational_log, "record_event", return_value={"recorded": True, "durable": True}) as write:
            result = reporting._record_clone_operational_event(
                agent_id,
                operational_state="busy",
                evolution_state="improving",
                implementation_state="functional",
                current_location="clone",
                current_activity="Completed a bounded task.",
                evidence="Verified test result.",
                clone_human_report={"human_readable_note": "Outcome: passed"},
            )
        self.assertTrue(result["durable"])
        write.assert_called_once()
        self.assertEqual(write.call_args.args[0], agent_id)
        self.assertEqual(write.call_args.args[1], "agent.self_reported")

    def test_master_bound_identity_cannot_write_even_with_supplied_report(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": "greenco-concierge-evolution-test"}), \
             patch.object(operational_log, "record_event") as write:
            result = reporting._record_clone_operational_event(
                "greenco-master-control",
                operational_state="idle",
                evolution_state="new",
                implementation_state="unknown",
                current_location="master",
                current_activity="Must not enter Clone stream.",
                evidence="No Clone evidence.",
                clone_human_report={"human_readable_note": "not authorized"},
            )
        self.assertEqual(result["reason"], "outside_clone_allowlist")
        write.assert_not_called()

    def test_non_clone_service_cannot_write_clone_operating_event(self):
        agent_id = sorted(CLONE_AGENT_IDS)[0]
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "another-service"}), \
             patch.object(operational_log, "record_event") as write:
            result = reporting._record_clone_operational_event(
                agent_id,
                operational_state="idle",
                evolution_state="new",
                implementation_state="unknown",
                current_location="other",
                current_activity="Must not enter Clone stream.",
                evidence="No Clone evidence.",
                clone_human_report={"human_readable_note": "not authorized"},
            )
        self.assertEqual(result["reason"], "not_clone_agent")
        write.assert_not_called()

    def test_clone_submit_records_locally_and_does_not_queue_database_write_before_isolation(self):
        agent_id = sorted(CLONE_AGENT_IDS)[0]
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }), patch("greenco_internal_progress.record_event", return_value={
            "recorded": True, "durable": False, "storage_scope": "container_local",
        }) as local_write, patch.object(
            operational_log, "record_event", return_value={"recorded": True, "durable": False}
        ) as op_write, patch.object(reporting._CLONE_REPORT_QUEUE, "put_nowait") as enqueue:
            result = reporting.submit(
                agent_id,
                operational_state="busy",
                evolution_state="improving",
                implementation_state="functional",
                current_location="clone",
                current_activity="Completed a bounded task.",
                evolution_notes="Outcome: completed. Evidence: local test.",
                evidence="Local acceptance test passed.",
            )
        self.assertEqual(result["status"], "local_only")
        self.assertTrue(result["progress_recorded"])
        self.assertTrue(result["operating_log_recorded"])
        self.assertTrue(result["database_writes_deferred"])
        local_write.assert_called_once()
        op_write.assert_called_once()
        enqueue.assert_not_called()

    def test_clone_system_component_can_self_report_before_database_isolation(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }), patch("greenco_internal_progress.record_event", return_value={
            "recorded": True, "durable": False, "storage_scope": "container_local",
        }) as local_write, patch.object(
            operational_log, "record_event", return_value={"recorded": True, "durable": False}
        ) as op_write, patch.object(reporting._CLONE_REPORT_QUEUE, "put_nowait") as enqueue:
            result = reporting.submit(
                "greenco-system-maintenance",
                operational_state="busy",
                evolution_state="improving",
                implementation_state="functional",
                current_location="clone",
                current_activity="Recorded a system maintenance status.",
                evolution_notes="Outcome: status recorded. Evidence: local test.",
                evidence="Local system component acceptance test.",
            )
        self.assertEqual(result["status"], "local_only")
        self.assertTrue(result["progress_recorded"])
        self.assertTrue(result["operating_log_recorded"])
        self.assertTrue(result["database_writes_deferred"])
        local_write.assert_called_once()
        op_write.assert_called_once()
        enqueue.assert_not_called()

    def test_clone_submit_rejects_master_bound_identity_before_local_logging(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }), patch("greenco_internal_progress.record_event") as local_write:
            result = reporting.submit(
                "greenco-master-control",
                operational_state="idle",
                evolution_state="new",
                implementation_state="unknown",
                current_location="master",
                current_activity="Must not enter Clone",
                evolution_notes="No Clone work",
                evidence="No Clone evidence",
            )
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["reason"], "outside_clone_agent_allowlist")
        local_write.assert_not_called()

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
