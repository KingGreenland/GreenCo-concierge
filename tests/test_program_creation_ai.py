import unittest
from unittest.mock import patch

from program_creation_ai import (
    generate_program_source,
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

    def test_plan_includes_review_only_project_execution_blueprint(self):
        result = program_creation_ai.create_program_plan({
            "title": "Build a creator website",
            "description": "Create a responsive website with member login and a content editor",
        })
        self.assertIsInstance(result.project_blueprint, dict)
        self.assertTrue(result.project_blueprint.get("tasks"))
        self.assertFalse(result.project_blueprint.get("execution_enabled", True))
        self.assertFalse(result.project_blueprint.get("deployment_enabled", True))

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
        reference_context = {
            "knowledge_state": "available",
            "results": [{
                "title": "Python architecture reference",
                "source_id": "fixture:python-architecture",
                "excerpt": "Prefer explicit interfaces and deterministic tests.",
                "license_status": "public_domain", "review_status": "approved",
            }],
            "authority": "reference_only",
        }
        with patch("greenco_agent_knowledge.draw_for_agent", return_value=reference_context):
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
        self.assertEqual(
            provider.call_args.args[0]["reference_context"][0]["source_id"],
            "fixture:python-architecture",
        )
        self.assertEqual(result["shared_knowledge_context"]["knowledge_state"], "available")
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

    def test_external_model_receives_only_approved_public_domain_knowledge(self):
        generated = {
            "title": "Safe tool", "language": "python", "model": "test-model",
            "source": "print('ok')\n", "provider": "openai",
            "execution_enabled": False, "deployment_enabled": False,
            "human_review_required": True,
        }
        reviewed = {
            "status": "static_review_passed", "repair_required": False,
            "findings": [], "validation_level": "parser_validated",
        }
        context = {
            "knowledge_state": "available",
            "results": [
                {"title": "Internal matrix volume", "source_id": "internal-1",
                 "excerpt": "private internal test text", "license_status": "internal",
                 "review_status": "approved"},
                {"title": "Public domain guide", "source_id": "public-1",
                 "excerpt": "public domain test text", "license_status": "public_domain",
                 "review_status": "approved"},
                {"title": "Unreviewed public guide", "source_id": "pending-1",
                 "excerpt": "pending content", "license_status": "public_domain",
                 "review_status": "pending"},
            ],
            "authority": "reference_only",
        }
        with patch("greenco_agent_knowledge.draw_for_agent", return_value=context):
            with patch("model_gateway.generate_source", return_value=generated) as provider:
                with patch("fix_coding_ai.review_source", return_value=reviewed):
                    generate_program_source({
                        "title": "Safe tool", "description": "Create a small safe Python helper.",
                        "category": "custom", "language": "python", "data_sensitivity": "public",
                        "provider_processing_approved": True, "model_usage_cost_approved": True,
                    })
        refs = provider.call_args.args[0]["reference_context"]
        self.assertEqual([item["source_id"] for item in refs], ["public-1"])


if __name__ == "__main__":
    unittest.main()
