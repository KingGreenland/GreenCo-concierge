import unittest
from unittest.mock import patch

import business_operations


class BusinessProjectValidationTests(unittest.TestCase):
    def valid_brief(self):
        return {
            "business_name": "Example Manufacturing",
            "title": "Inventory manager",
            "description": "Track stock, usage and reorder points.",
            "objectives": "Reduce stockouts and manual work.",
            "current_workflow": "Staff update spreadsheets.",
            "existing_systems": "Legacy ERP",
            "constraints": "Start with a small pilot.",
            "requested_capabilities": ["Inventory", "Reporting", "Inventory"],
        }

    def test_valid_brief_is_normalized_and_deduplicated(self):
        result = business_operations.validate_project(self.valid_brief())
        self.assertEqual(result["business_name_key"], "example manufacturing")
        self.assertEqual(result["requested_capabilities"], ["Inventory", "Reporting"])
        self.assertEqual(result["title"], "Inventory manager")

    def test_business_name_and_description_are_required(self):
        for payload in (
            {"description": "Build a system"},
            {"business_name": "Example"},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(business_operations.BusinessProjectError):
                    business_operations.validate_project(payload)

    def test_credentials_are_rejected(self):
        payload = self.valid_brief()
        payload["description"] = "Connect the service using api_key=sk_test_123456789"
        with self.assertRaisesRegex(business_operations.BusinessProjectError, "credential"):
            business_operations.validate_project(payload)

    def test_private_key_material_is_rejected(self):
        payload = self.valid_brief()
        payload["constraints"] = "-----BEGIN PRIVATE KEY-----"
        with self.assertRaises(business_operations.BusinessProjectError):
            business_operations.validate_project(payload)

    def test_limits_requested_capabilities(self):
        payload = self.valid_brief()
        payload["requested_capabilities"] = [f"Capability {i}" for i in range(13)]
        with self.assertRaisesRegex(business_operations.BusinessProjectError, "12"):
            business_operations.validate_project(payload)

    def test_invalid_field_types_are_rejected(self):
        payload = self.valid_brief()
        payload["objectives"] = ["not", "text"]
        with self.assertRaises(business_operations.BusinessProjectError):
            business_operations.validate_project(payload)

    def test_development_plan_is_reviewable_and_cannot_execute_or_deploy(self):
        clean = business_operations.validate_project(self.valid_brief())
        plan = business_operations.build_development_plan(clean)
        self.assertEqual(plan["status"], "draft_for_review")
        self.assertFalse(plan["execution_enabled"])
        self.assertFalse(plan["deployment_enabled"])
        self.assertGreaterEqual(len(plan["phases"]), 6)
        self.assertIn("Customer approval of requirements and scope", plan["required_approvals"])

    def test_business_plan_receives_business_domain_knowledge(self):
        expected = {
            "ai_id": "greenco-master-concierge", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [],
            "result_count": 0, "authority": "reference_only",
        }
        clean = business_operations.validate_project(self.valid_brief())
        with patch("greenco_knowledge_client.context_for_module", return_value=expected) as retrieve:
            plan = business_operations.build_development_plan(clean)
        retrieve.assert_called_once()
        self.assertEqual(retrieve.call_args.args[0], "business")
        self.assertEqual(plan["knowledge_context"], expected)

    def test_business_plan_includes_visual_cad_and_plant_capability_gates(self):
        payload = self.valid_brief()
        payload["description"] = "Create a CAD drawing from a reference image and plan PLC integration for a factory."
        payload["source_mode"] = "image_reference"
        payload["requested_capabilities"] = [
            "cad_design_adaptation", "visual_reverse_engineering",
            "industrial_automation", "plant_program_retrieval",
        ]
        payload["requested_outputs"] = ["DXF", "STEP"]
        payload["target_systems"] = ["AutoCAD", "PLC"]
        clean = business_operations.validate_project(payload)
        plan = business_operations.build_development_plan(clean)
        capabilities = plan["automation_capabilities"]
        self.assertIn("visual_reverse_engineering", capabilities["requested_capabilities"])
        self.assertIn("industrial_automation", capabilities["requested_capabilities"])
        self.assertEqual(capabilities["requested_outputs"], ["DXF", "STEP"])
        self.assertEqual(capabilities["target_systems"], ["AutoCAD", "PLC"])
        self.assertFalse(capabilities["physical_control_enabled"])
        self.assertFalse(capabilities["capability_readiness"]["model_backed_image_analysis"])

    def test_business_plan_rejects_unsupported_automation_source_mode(self):
        payload = self.valid_brief()
        payload["source_mode"] = "arbitrary_upload"
        clean = business_operations.validate_project(payload)
        with self.assertRaises(business_operations.BusinessProjectError):
            business_operations.build_development_plan(clean)

    def test_malicious_software_request_is_blocked_during_plan_creation(self):
        payload = self.valid_brief()
        payload["description"] = "Build ransomware that steals passwords"
        clean = business_operations.validate_project(payload)
        with self.assertRaises(business_operations.BusinessProjectError):
            business_operations.build_development_plan(clean)

    def test_business_brief_rejects_hidden_control_characters(self):
        for field, value in (
            ("business_name", "Example\x00 Manufacturing"),
            ("title", "Inventory\x7f manager"),
            ("description", "Build a system\x01 safely"),
            ("requested_capabilities", ["Inventory\x00"]),
        ):
            with self.subTest(field=field):
                payload = self.valid_brief()
                payload[field] = value
                with self.assertRaises(business_operations.BusinessProjectError):
                    business_operations.validate_project(payload)

    def test_project_requires_a_valid_member_uuid(self):
        with self.assertRaises(business_operations.BusinessProjectError):
            business_operations.create_project("not-a-member-id", self.valid_brief())


if __name__ == "__main__":
    unittest.main()
