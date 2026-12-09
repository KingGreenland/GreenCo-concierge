import unittest
from unittest.mock import patch

from program_creation_ai import (
    generate_program_source,
    lifecycle_project_generator,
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

    def test_classifies_broad_program_domains_and_avoids_substring_false_matches(self):
        examples = {
            "Create an Android app for field workers.": "mobile_application",
            "Build a Windows desktop application.": "desktop_application",
            "Create a video game with accessible controls.": "game",
            "Build a robotic arm controller.": "robotics",
            "Design a production line monitoring system.": "manufacturing",
            "Automate nightly file processing.": "automation",
            "Build a data pipeline for sensor readings.": "data_pipeline",
            "Create an e-commerce checkout.": "e_commerce",
            "Build a multi-agent research assistant.": "ai_agent",
            "Create a defensive vulnerability assessment tool.": "cybersecurity_defense",
            "Build an audio production editor.": "creative_media",
            "Create a responsive web app.": "web_application",
            "Build a simulation of fluid dynamics.": "simulation",
            "Design a scientific experiment tracker.": "scientific",
        }
        for description, expected in examples.items():
            with self.subTest(description=description):
                self.assertEqual(build_program_request({"description": description}).category, expected)
        self.assertEqual(build_program_request({"description": "Create a rapid dashboard."}).category, "custom")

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
        self.assertIn("use_typed_requirements_and_explicit_acceptance_criteria", plan.logic_contract["universal_logic"])
        self.assertEqual(plan.logic_contract["specialization_category"], "accounting")
        self.assertIn("maintain_auditable_balanced_transaction_records", plan.logic_contract["specialization_logic"])
        self.assertFalse(plan.execution_enabled)
        self.assertFalse(plan.deployment_enabled)
        self.assertIn(
            "Privacy and data-classification review before real data is used",
            plan.required_approvals,
        )

    def test_plan_includes_adjacent_build_bundle_and_nonactive_revenue_share_terms(self):
        plan = create_program_plan({
            "description": "Create a small inventory tracking program."
        })
        self.assertEqual(
            plan.adjacent_build_rule["rule_id"],
            "greenco-adjacent-build-v1",
        )
        self.assertIn(
            "persistent_worker_work_table",
            plan.adjacent_build_rule["required_artifacts"],
        )
        self.assertEqual(plan.commercial_terms["customer_upfront_creation_fee_minor"], 0)
        self.assertEqual(plan.commercial_terms["participation_rate_bps"], 500)
        self.assertFalse(plan.commercial_terms["collection_enabled"])
        self.assertEqual(
            plan.commercial_terms["preview_ledger_adapter"],
            "member_commercial.associate_program_income",
        )
        self.assertIn("settlement_status=settled", plan.commercial_terms["required_preview_inputs"])
        self.assertIn("settlement_evidence_ref", plan.commercial_terms["required_preview_inputs"])
        self.assertIn("accepted_agreement_ref", plan.commercial_terms["required_preview_inputs"])
        self.assertIn(
            "accepted written customer agreement",
            plan.commercial_terms["activation_requirements"],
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


    def test_rejects_unhashable_category_and_sensitivity_values(self):
        for field, invalid in (
            ("category", []), ("category", {}), ("category", 1),
            ("data_sensitivity", []), ("data_sensitivity", {}),
            ("data_sensitivity", 1), ("data_sensitivity", True),
        ):
            with self.subTest(field=field, invalid=invalid):
                with self.assertRaises(ProgramRequestError):
                    build_program_request({
                        "description": "Create a safe workflow application.",
                        field: invalid,
                    })

    def test_generation_hands_reviewable_source_to_fix_coding_ai_without_execution(self):
        generated = {
            "title": "Safe tool", "language": "python", "model": "test-model",
            "source": "def main():\n    return 'ok'\n", "provider": "openai",
            "execution_enabled": False, "deployment_enabled": False,
            "human_review_required": True,
        }
        reviewed = {
            "status": "static_review_passed", "repair_required": False,
            "findings": [], "validation_level": "parser_validated",
        }
        with patch("model_gateway.generate_source", return_value=generated) as provider:
            with patch("fix_coding_ai.review_source", return_value=reviewed) as coding:
                result = generate_program_source({
                    "title": "Safe tool",
                    "description": "Create a small safe Python helper.",
                    "category": "custom",
                    "language": "python",
                    "data_sensitivity": "public",
                    "provider_processing_approved": True,
                    "model_usage_cost_approved": True,
                    "constraints": ["Use standard library"],
                })
        provider.assert_called_once()
        self.assertTrue(provider.call_args.args[0]["provider_processing_approved"])
        self.assertTrue(provider.call_args.args[0]["model_usage_cost_approved"])
        coding.assert_called_once()
        self.assertEqual(result["status"], "generated_for_review")
        self.assertEqual(result["artifact"]["filename"], "main.py")
        self.assertFalse(result["source_written"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])
        self.assertTrue(result["human_review_required"])
        self.assertEqual(result["adjacent_build_rule"]["rule_id"], "greenco-adjacent-build-v1")
        self.assertEqual(result["logic_contract"]["specialization_category"], "custom")
        self.assertIn("use_typed_requirements_and_explicit_acceptance_criteria", result["logic_contract"]["universal_logic"])
        self.assertEqual(provider.call_args.args[0]["logic_contract"], result["logic_contract"])
        self.assertEqual(result["commercial_terms"]["participation_rate_bps"], 500)
        self.assertFalse(result["commercial_terms"]["collection_enabled"])

    def test_rejects_control_characters_in_brief_and_lists(self):
        for description in ("bad\x00brief", "bad\x01brief", "bad\x7fbrief"):
            with self.subTest(description=description):
                with self.assertRaises(ProgramRequestError):
                    build_program_request({"description": description})
        with self.assertRaises(ProgramRequestError):
            build_program_request({
                "description": "Create a safe workflow application.",
                "languages": ["Python\x00"],
            })


    def test_lifecycle_project_generator_uses_multi_file_provider_adapter(self):
        files = {
            "main.py": "def run():\\n    return 'ok'\\n",
            "tests/test_main.py": "def test_run():\\n    assert True\\n",
        }
        with patch("model_gateway.generate_project", return_value={
            "files": files, "provider": "openai", "model": "test-model", "file_count": 2,
        }) as provider:
            result = lifecycle_project_generator({
                "operation": "create",
                "request": {
                    "title": "Lifecycle project",
                    "description": "Create a safe Python project.",
                    "data_sensitivity": "public",
                    "constraints": ["Use standard library"],
                },
                "provider_processing_approved": True,
                "model_usage_cost_approved": True,
            })
        provider.assert_called_once()
        self.assertEqual(result["files"], files)
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["deployment_enabled"])
        self.assertTrue(result["human_review_required"])
        self.assertTrue(provider.call_args.args[0]["provider_processing_approved"])
        self.assertTrue(provider.call_args.args[0]["model_usage_cost_approved"])

    def test_lifecycle_project_repair_requires_existing_files_and_findings(self):
        with self.assertRaises(ProgramRequestError):
            lifecycle_project_generator({
                "operation": "repair",
                "request": {
                    "title": "Repair",
                    "description": "Repair a safe project.",
                    "data_sensitivity": "public",
                    "constraints": [],
                },
                "provider_processing_approved": True,
                "model_usage_cost_approved": True,
            })

    def test_lifecycle_project_repair_passes_complete_context_to_generator(self):
        files = {
            "main.py": "def run():\\n    return 'fixed'\\n",
            "tests/test_main.py": "def test_run():\\n    assert True\\n",
        }
        with patch("model_gateway.generate_project", return_value={
            "files": files, "provider": "openai", "model": "test-model", "file_count": 2,
        }) as provider:
            result = lifecycle_project_generator({
                "operation": "repair",
                "request": {
                    "title": "Repair",
                    "description": "Repair a safe project.",
                    "data_sensitivity": "public",
                    "constraints": [],
                },
                "existing_files": {"main.py": "def run():\\n    return None\\n"},
                "findings": [{"code": "TEST_FAIL", "detail": "Expected fixed return value."}],
                "provider_processing_approved": True,
                "model_usage_cost_approved": True,
            })
        self.assertEqual(result["operation"], "repair")
        self.assertIn("Existing project and findings JSON", provider.call_args.args[0]["description"])
        self.assertTrue(any(item.startswith("Return the complete project") for item in provider.call_args.args[0]["constraints"]))

if __name__ == "__main__":
    unittest.main()
