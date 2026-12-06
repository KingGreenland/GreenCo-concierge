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

    def test_program_plan_includes_shared_librarian_context(self):
        expected = {
            "ai_id": "greenco-program-creation-ai", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [
                {"title": "API design", "source": "api/design.md", "excerpt": "Use versioned contracts."}
            ], "result_count": 1, "authority": "reference_only",
        }
        with patch("greenco_knowledge_client.context_for_module", return_value=expected) as retrieve:
            plan = create_program_plan({
                "description": "Create a versioned API for inventory management.",
                "data_sensitivity": "internal",
            })
        retrieve.assert_called_once()
        self.assertEqual(plan.knowledge_context, expected)
        self.assertEqual(plan.knowledge_context["authority"], "reference_only")

    def test_game_creation_uses_shared_program_creation_knowledge(self):
        import game_creation
        expected = {
            "ai_id": "greenco-program-creation-ai", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [],
            "result_count": 0, "authority": "reference_only",
        }
        with patch("greenco_knowledge_client.context_for_module", return_value=expected):
            plan = game_creation.create_game_plan({"concept": "A cooperative recycling adventure"})
        self.assertEqual(plan["knowledge_context"], expected)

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

if __name__ == "__main__":
    unittest.main()
