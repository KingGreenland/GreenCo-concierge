import tempfile
import unittest
from pathlib import Path

import clone_qualification_campaign as campaign


class CloneQualificationCampaignTests(unittest.TestCase):
    def test_catalog_contains_exactly_100_ordered_unique_cases(self):
        cases = campaign.load_cases()
        self.assertEqual(len(cases), 100)
        self.assertEqual([row["case_id"] for row in cases], list(campaign.EXPECTED_CASE_IDS))
        self.assertEqual(len({row["section"] for row in cases}), 10)
        self.assertTrue(all(row["catalog_state"] == "pending" for row in cases))

    def test_preflight_blocks_render_sandbox_provider_and_does_not_execute(self):
        report = campaign.preflight(sandbox_status={
            "provider": "render_sandboxes",
            "execution_enabled": True,
        })
        self.assertEqual(report["gate"], "blocked")
        self.assertFalse(report["execution_authorized"])
        self.assertEqual(report["end_to_end_cases_executed"], 0)
        self.assertEqual(report["end_to_end_cases_passed"], 0)
        self.assertFalse(report["safety"]["generated_code_executed"])

    def test_preflight_requires_every_clone_isolation_control(self):
        controls = {key: True for key in campaign._REQUIRED_ISOLATION}
        controls["cleanup_verified"] = False
        report = campaign.preflight(sandbox_status={
            "provider": "clone_owned",
            "execution_enabled": True,
            "isolation_controls": controls,
        })
        self.assertEqual(report["gate"], "blocked")
        self.assertEqual(report["missing_isolation_controls"], ["cleanup_verified"])

    def test_preflight_ready_is_only_a_gate_not_a_case_pass(self):
        report = campaign.preflight(sandbox_status={
            "provider": "clone_owned",
            "execution_enabled": True,
            "isolation_attestation_verified": True,
            "isolation_controls": {key: True for key in campaign._REQUIRED_ISOLATION},
        })
        self.assertEqual(report["gate"], "ready_for_per_run_owner_approval")
        self.assertTrue(report["execution_gate_ready"])
        self.assertFalse(report["execution_authorized"])
        self.assertTrue(report["per_run_owner_approval_required"])
        self.assertEqual(report["end_to_end_cases_passed"], 0)

    def test_mocked_execution_evidence_is_rejected(self):
        with self.assertRaises(campaign.QualificationCampaignError):
            campaign.validate_case_evidence("001", {
                "execution_mode": "mocked_sandbox",
                "independent_oracle_passed": True,
                "artifact_sha256": "a" * 64,
                "oracle_sha256": "b" * 64,
                "evidence_ref": "synthetic://mock",
            }, {"provider": "render_sandboxes", "execution_enabled": True})

    def test_case_evidence_requires_specific_per_run_owner_approval(self):
        status = {
            "provider": "clone_owned",
            "execution_enabled": True,
            "isolation_controls": {key: True for key in campaign._REQUIRED_ISOLATION},
        }
        with self.assertRaisesRegex(campaign.QualificationCampaignError, "specific owner approval"):
            campaign.validate_case_evidence("001", {
                "execution_mode": "exact_artifact_in_clone_sandbox",
                "independent_oracle_passed": True,
                "artifact_sha256": "a" * 64,
                "oracle_sha256": "b" * 64,
                "evidence_ref": "run://qualification/001",
            }, status)

    def test_case_evidence_waits_for_independent_review_and_owner_approval(self):
        status = {
            "provider": "clone_owned",
            "execution_enabled": True,
            "isolation_controls": {key: True for key in campaign._REQUIRED_ISOLATION},
        }
        result = campaign.validate_case_evidence("001", {
            "execution_mode": "exact_artifact_in_clone_sandbox",
            "per_run_owner_approval": True,
            "approval_ref": "owner-approval://test-run-001",
            "independent_oracle_passed": True,
            "artifact_sha256": "a" * 64,
            "oracle_sha256": "b" * 64,
            "evidence_ref": "run://qualification/001",
        }, status)
        self.assertEqual(result["case_status"], "awaiting_independent_review")
        self.assertFalse(result["case_marked_passed"])
        self.assertFalse(result["persisted"])
        self.assertTrue(result["per_run_owner_approval_verified"])
        self.assertFalse(result["final_owner_acceptance_approved"])

    def test_qualification_campaign_is_registered_in_internal_test_catalog(self):
        import internal_test_system
        component = next(
            row for row in internal_test_system.COMPONENTS
            if row["id"] == "clone_qualification_campaign"
        )
        self.assertEqual(component["module"], "clone_qualification_campaign.py")
        self.assertIn("static", component["safe_tests"])
        self.assertIn("synthetic", component["safe_tests"])
        self.assertEqual(component["protected_tests"], [])

    def test_catalog_rejects_wrong_repository_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(campaign.QualificationCampaignError):
                campaign.load_cases(Path(directory))


if __name__ == "__main__":
    unittest.main()
