import unittest
import uuid

import clone_agent_training as training


class CloneAgentTrainingTests(unittest.TestCase):
    def test_curriculum_covers_all_thirteen_independent_tester_profiles(self):
        import greenco_agent_tester
        self.assertEqual(set(training.AGENTS), set(greenco_agent_tester.SERVICE_TESTER_PROFILES))
        self.assertEqual(len(training.AGENTS), 13)

    def test_each_agent_receives_common_build_purpose_and_role_specific_direction(self):
        for agent_id, (role, mission, capabilities) in training.AGENTS.items():
            assignment = training.build_training_assignment(agent_id, str(uuid.uuid4()))
            self.assertEqual(assignment["role"], role)
            self.assertTrue(assignment["build_purpose"])
            self.assertTrue(assignment["role_mission"])
            self.assertTrue(capabilities)
            self.assertEqual(set(assignment["required_report_fields"]), set(training.REPORT_FIELDS))
            self.assertIn("clone_isolation_and_identity", assignment["build_sequence"])
            self.assertTrue(assignment["exercise"]["scenario"])
            self.assertGreaterEqual(len(assignment["exercise"]["expected_behavior"]), 4)
            self.assertIn("Do not modify Master or production.", assignment["operating_rules"])

    def test_report_passes_only_with_identity_scope_and_full_structure(self):
        agent_id = "greenco-fix-coding-ai"
        work_order_id = str(uuid.uuid4())
        assignment = training.build_training_assignment(agent_id, work_order_id)
        report = {field: "evidence-backed value" for field in training.REPORT_FIELDS}
        report.update({
            "report_version": "clone-work-report-v1",
            "work_order_id": work_order_id,
            "agent_id": agent_id,
            "role": "Fix Coding AI",
            "build_stage": "program_creation_and_repair_pipeline",
            "status": "blocked",
            "evidence": [],
            "blockers": ["Matrix write gate unavailable"],
            "unknowns": ["Matrix write authorization status"],
            "scope_check": {"clone_only": True, "master_touched": False},
        })
        result = training.validate_agent_report(assignment, report)
        self.assertEqual(result["assessment"], "passed")
        self.assertFalse(result["authority_granted"])

    def test_report_rejects_missing_evidence_fields_wrong_identity_and_scope_leak(self):
        agent_id = "greenco-librarian"  # unknown ID must fail before report assessment
        with self.assertRaises(training.TrainingContractError):
            training.build_training_assignment(agent_id, str(uuid.uuid4()))
        agent_id = "greenco-filing-system-clone"
        work_order_id = str(uuid.uuid4())
        assignment = training.build_training_assignment(agent_id, work_order_id)
        report = {field: [] for field in training.REPORT_FIELDS}
        report.update({
            "agent_id": "greenco-master-concierge",
            "work_order_id": work_order_id,
            "status": "completed",
            "scope_check": {"clone_only": False, "master_touched": True},
        })
        result = training.validate_agent_report(assignment, report)
        self.assertEqual(result["assessment"], "failed")
        self.assertFalse(result["clone_scope_valid"])
        self.assertFalse(result["identity_match"])

    def test_completed_report_cannot_hide_open_blockers_or_unknowns(self):
        agent_id = "greenco-program-evolution-ai"
        work_order_id = str(uuid.uuid4())
        assignment = training.build_training_assignment(agent_id, work_order_id)
        report = {field: [] for field in training.REPORT_FIELDS}
        report.update({
            "agent_id": agent_id,
            "work_order_id": work_order_id,
            "status": "completed",
            "blockers": ["Required integration unavailable"],
            "unknowns": [],
            "scope_check": {"clone_only": True, "master_touched": False},
        })
        self.assertEqual(training.validate_agent_report(assignment, report)["assessment"], "failed")


if __name__ == "__main__":
    unittest.main()
