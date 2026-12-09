"""Vertical acceptance tests for the first create-anything function.

This exercises the existing planning, versioning, static-review, and governance
organs together using synthetic local inputs. It intentionally does not call a
model provider, execute generated code, write project artifacts, or deploy.
"""
import unittest

from program_creation_workbench import (
    analyze_project_request,
    create_version_manifest,
    analyze_upgrade,
)
from fix_coding_ai import review_project
from evolution_governance import (
    build_proposal,
    approval_decision,
    canary_eligibility,
    EvolutionProposalError,
)


class ProgramCreationVerticalAcceptanceTests(unittest.TestCase):
    def _plan(self):
        return analyze_project_request({
            "title": "Synthetic inventory service",
            "description": (
                "Create a Python inventory application with stock movement "
                "records, role-based access, and an auditable change history."
            ),
            "language": "python",
            "data_sensitivity": "internal",
            "constraints": ["Synthetic data only", "No external network access"],
        })

    def test_plan_to_versioned_artifact_to_static_review(self):
        analysis = self._plan()
        self.assertEqual(analysis["analysis_status"], "draft_for_review")
        self.assertFalse(analysis["provider_called"])
        self.assertFalse(analysis["source_generated"])
        self.assertFalse(analysis["execution_enabled"])
        self.assertFalse(analysis["deployment_enabled"])

        plan = analysis["plan"]
        source_v1 = (
            'def calculate_available(stock, reserved):\n'
            '    if stock < 0 or reserved < 0:\n'
            '        raise ValueError("quantities must be non-negative")\n'
            '    return stock - reserved\n'
        )
        source_v2 = source_v1 + (
            '\n\ndef is_reorder_required(available, threshold):\n'
            '    return available <= threshold\n'
        )
        v1 = create_version_manifest(
            project_id="synthetic-inventory-service",
            title="Synthetic Inventory Service",
            version="1.0.0",
            files={"src/inventory.py": source_v1},
            plan=plan,
        )
        v2 = create_version_manifest(
            project_id="synthetic-inventory-service",
            title="Synthetic Inventory Service",
            version="1.1.0",
            parent_version="1.0.0",
            files={"src/inventory.py": source_v2},
            plan=plan,
        )
        upgrade = analyze_upgrade(v1, v2)
        self.assertEqual(upgrade["from_version"], "1.0.0")
        self.assertEqual(upgrade["to_version"], "1.1.0")
        self.assertEqual(upgrade["compatibility_assessment"], "candidate_backward_compatible")
        self.assertFalse(upgrade["apply_performed"])
        self.assertFalse(upgrade["execution_enabled"])
        self.assertFalse(upgrade["deployment_enabled"])

        review = review_project({
            "title": "Synthetic Inventory Service",
            "project_context": "Synthetic acceptance fixture; no real customer data.",
            "files": [{"path": "src/inventory.py", "source": source_v2}],
        })
        self.assertEqual(review["status"], "static_review_passed")
        self.assertFalse(review["repair_required"])
        self.assertEqual(review["validation_coverage"]["parser_validated_files"], 1)
        self.assertFalse(review["controls"]["source_modified"])
        self.assertFalse(review["controls"]["execution"])
        self.assertFalse(review["controls"]["deployment"])
        self.assertTrue(review["controls"]["human_review_required"])
        self.assertTrue(review["controls"]["machine_validation_required"])

    def test_independent_approval_and_canary_gates_are_separate(self):
        proposal = build_proposal({
            "title": "Inventory program upgrade",
            "problem": "Add reorder threshold support.",
            "proposed_change": "Add a versioned, backward-compatible reorder check.",
            "author": "program_creation_ai",
            "evidence": ["synthetic-acceptance-review:passed"],
            "affected_areas": ["program_creation"],
            "risk_level": "medium",
            "reversible": True,
            "tests_required": ["unit", "static-review", "upgrade-compatibility"],
            "rollback_plan": "Restore the previous content-addressed project manifest.",
        })
        with self.assertRaises(EvolutionProposalError):
            approval_decision(
                proposal, "program_creation_ai", True, True,
                "The author cannot approve its own work.",
            )
        decision = approval_decision(
            proposal, "independent_qa_reviewer", True, True,
            "Synthetic vertical acceptance checks passed.",
        )
        self.assertEqual(decision["status"], "approved")
        self.assertNotEqual(decision["approver"], proposal.author)

        canary = canary_eligibility(
            proposal,
            tests_passed=True,
            monitoring_ready=True,
            rollback_verified=True,
            owner_pre_authorized=True,
        )
        self.assertFalse(canary["eligible"])
        self.assertTrue(any("Only low-risk" in reason for reason in canary["reasons"]))

    def test_incomplete_or_failed_evidence_cannot_be_approved(self):
        proposal = build_proposal({
            "title": "Inventory repair",
            "problem": "A defect was reported.",
            "proposed_change": "Correct input validation.",
            "author": "fix_coding_ai",
            "evidence": ["synthetic-test-report:failed"],
            "affected_areas": ["program_creation"],
            "risk_level": "high",
            "reversible": True,
            "tests_required": ["regression"],
            "rollback_plan": "Restore the last verified artifact.",
        })
        with self.assertRaises(EvolutionProposalError):
            approval_decision(
                proposal, "independent_qa_reviewer", True, False,
                "Regression evidence is failing.",
            )


if __name__ == "__main__":
    unittest.main()
