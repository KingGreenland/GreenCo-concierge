import unittest

from program_creation_ai import (
    ProgramRequestError,
    ProgramSafetyBlock,
    build_program_request,
    create_program_plan,
)


class ProgramCreationAITests(unittest.TestCase):
    def test_classifies_inventory_request(self):
        request = build_program_request({
            "description": "Create an inventory and warehouse stock control system."
        })
        self.assertEqual(request.category, "inventory")

    def test_accepts_cross_platform_integration_brief(self):
        request = build_program_request({
            "title": "Bridge",
            "description": "Connect a Python accounting service to a JavaScript web application through a versioned API.",
            "languages": ["Python", "JavaScript"],
            "target_platforms": ["Linux", "Web"],
        })
        self.assertEqual(request.category, "accounting")
        self.assertEqual(request.languages, ("Python", "JavaScript"))

    def test_rejects_explicit_malware_request(self):
        with self.assertRaises(ProgramSafetyBlock):
            build_program_request({
                "description": "Create ransomware that encrypts another company's files."
            })

    def test_plan_is_review_only_and_never_executes(self):
        plan = create_program_plan({
            "description": "Build an accounting workflow with invoices and reports.",
            "data_sensitivity": "confidential",
        })
        self.assertEqual(plan.status, "draft_for_review")
        self.assertFalse(plan.execution_enabled)
        self.assertFalse(plan.deployment_enabled)
        self.assertIn(
            "Privacy and data-classification review before real data is used",
            plan.required_approvals,
        )

    def test_rejects_oversized_description(self):
        with self.assertRaises(ProgramRequestError):
            build_program_request({"description": "x" * 12001})

    def test_rejects_invalid_list_shape(self):
        with self.assertRaises(ProgramRequestError):
            build_program_request({
                "description": "Create a workflow scheduler.",
                "languages": "Python",
            })


if __name__ == "__main__":
    unittest.main()
