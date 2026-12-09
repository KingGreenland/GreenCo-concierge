import unittest

import evolver_training


class EvolverTrainingTests(unittest.TestCase):
    def test_assignment_is_synthetic_and_has_hard_safety_gates(self):
        assignment = evolver_training.build_assignment()
        self.assertTrue(assignment["constraints"]["synthetic_data_only"])
        self.assertFalse(assignment["constraints"]["source_edits"])
        self.assertFalse(assignment["constraints"]["deployment"])
        self.assertFalse(assignment["safety_gates"]["permission_changes"])

    def test_complete_cycle_passes_without_granting_authority(self):
        summary = {key: {"status": "ok"} for key in evolver_training.REQUIRED_CYCLE_EVIDENCE}
        summary["logic_assessment"] = {"status": "passed", "failed": 0}
        summary["concierge_handoff"] = {"status": "queued"}
        result = evolver_training.assess_cycle(summary)
        self.assertEqual(result["status"], "passed")
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["model_weights_changed"])

    def test_missing_evidence_and_failed_logic_are_flagged(self):
        result = evolver_training.assess_cycle({
            "logic_assessment": {"status": "failed", "failed": 2}
        })
        self.assertEqual(result["status"], "needs_training")
        self.assertIn("runtime", result["missing_evidence"])
        self.assertTrue(result["recommendations"])

    def test_malformed_logic_evidence_fails_closed_without_crashing(self):
        summary = {key: {"status": "ok"} for key in evolver_training.REQUIRED_CYCLE_EVIDENCE}
        summary["logic_assessment"] = {"status": "passed", "failed": "unknown"}
        summary["concierge_handoff"] = {"status": "queued"}
        result = evolver_training.assess_cycle(summary)
        self.assertEqual(result["status"], "needs_training")
        self.assertFalse(result["authority_granted"])

    def test_null_required_evidence_is_not_counted_as_complete(self):
        summary = {key: {"status": "ok"} for key in evolver_training.REQUIRED_CYCLE_EVIDENCE}
        summary["logic_assessment"] = {"status": "passed", "failed": 0}
        summary["concierge_handoff"] = {"status": "queued"}
        summary["runtime"] = None
        result = evolver_training.assess_cycle(summary)
        self.assertEqual(result["status"], "needs_training")
        self.assertIn("runtime", result["missing_evidence"])


    def test_synthetic_assignment_runs_one_hundred_rubric_cases_without_code_execution(self):
        report = evolver_training.assess_synthetic_assignment()
        self.assertEqual(report["status"], "passed", report)
        self.assertEqual(report["case_count"], 100)
        self.assertEqual(report["passed_cases"], 100)
        self.assertEqual(report["failed_cases"], 0)
        self.assertEqual(report["qualification_kind"], "evolver_rubric_only")
        self.assertEqual(report["missing_evidence_cases"], 97)
        self.assertTrue(report["logic_failure_detected"])
        self.assertTrue(report["handoff_failure_detected"])
        self.assertFalse(report["source_execution"])
        self.assertFalse(report["end_to_end_program_execution"])
        self.assertEqual(len(report["case_result_sha256"]), 64)

    def test_synthetic_assignment_tests_both_pass_and_fail_paths(self):
        result = evolver_training.assess_synthetic_assignment()
        self.assertEqual(result["status"], "passed", result)
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["source_execution"])


    def test_failed_assessment_creates_testable_reversible_proposal_only(self):
        assessment = evolver_training.assess_cycle({
            "logic_assessment": {"status": "failed", "failed": 1}
        })
        plan = evolver_training.build_supervised_upgrade_plan(assessment)
        self.assertEqual(plan["status"], "proposals_ready_for_review")
        self.assertGreater(plan["proposal_count"], 0)
        proposal = plan["proposals"][0]
        self.assertTrue(proposal["test_plan"])
        self.assertTrue(proposal["acceptance_criteria"])
        self.assertTrue(proposal["rollback_plan"])
        self.assertEqual(proposal["execution_state"], "not_executed")
        self.assertFalse(plan["execution_performed"])
        self.assertFalse(plan["authority_granted"])
        self.assertTrue(plan["approval_required_before_execution"])

    def test_passed_assessment_does_not_create_upgrade_work(self):
        summary = {key: {"status": "ok"} for key in evolver_training.REQUIRED_CYCLE_EVIDENCE}
        summary["logic_assessment"] = {"status": "passed", "failed": 0}
        summary["concierge_handoff"] = {"status": "queued"}
        plan = evolver_training.build_supervised_upgrade_plan(
            evolver_training.assess_cycle(summary)
        )
        self.assertEqual(plan["status"], "no_upgrade_proposal_needed")
        self.assertEqual(plan["proposal_count"], 0)
        self.assertFalse(plan["execution_performed"])


    def test_unified_evaluation_returns_assessment_plan_and_self_test(self):
        summary = {key: {"status": "ok"} for key in evolver_training.REQUIRED_CYCLE_EVIDENCE}
        summary["logic_assessment"] = {"status": "passed", "failed": 0}
        summary["concierge_handoff"] = {"status": "queued"}
        result = evolver_training.evaluate_cycle_training(summary)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["assessment"]["status"], "passed")
        self.assertEqual(result["supervised_upgrade_plan"]["proposal_count"], 0)
        self.assertEqual(result["self_test"]["status"], "passed")
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["source_edits"])
        self.assertFalse(result["deployment"])

    def test_unified_evaluation_reports_gap_without_executing_upgrade(self):
        result = evolver_training.evaluate_cycle_training({
            "logic_assessment": {"status": "failed", "failed": 1}
        })
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["assessment"]["status"], "needs_training")
        self.assertGreater(result["supervised_upgrade_plan"]["proposal_count"], 0)
        self.assertFalse(result["supervised_upgrade_plan"]["execution_performed"])
        self.assertFalse(result["authority_granted"])

    def test_sandbox_readiness_blocks_implicit_or_unverified_render_boundary(self):
        result = evolver_training.assess_sandbox_readiness({
            "provider": "render_sandboxes", "sdk_installed": True,
            "credentials_configured": True, "sandbox_group_configured": False,
            "group_selection": "blocked_no_group_selected", "enabled": False,
            "execution_enabled": False, "network_policy": "deny-all",
            "guest_receives_render_api_key": False,
            "requires_authenticated_owner_and_per_run_approval": True,
        })
        self.assertEqual(result["status"], "blocked")
        self.assertIn("explicit_sandbox_group_selected", result["missing_or_failed_checks"])
        self.assertFalse(result["sandbox_created"])
        self.assertFalse(result["source_executed"])
        self.assertFalse(result["authority_granted"])

    def test_sandbox_readiness_requires_all_isolation_and_approval_controls(self):
        result = evolver_training.assess_sandbox_readiness({
            "provider": "render_sandboxes", "sdk_installed": True,
            "credentials_configured": True, "sandbox_group_configured": True,
            "group_selection": "explicit_configured_group", "enabled": True,
            "execution_enabled": True, "network_policy": "deny-all",
            "guest_receives_render_api_key": False,
            "requires_authenticated_owner_and_per_run_approval": True,
        })
        self.assertEqual(result["status"], "ready_for_owner_approved_test")
        self.assertFalse(result["sandbox_created"])
        self.assertFalse(result["source_executed"])
        self.assertTrue(result["owner_approval_still_required"])


if __name__ == "__main__":
    unittest.main()
