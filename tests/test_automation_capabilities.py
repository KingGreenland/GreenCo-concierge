import unittest

import automation_capabilities as capabilities


class CapabilityPlanningTests(unittest.TestCase):
    def plan(self, **overrides):
        payload = {"description": "Create an inventory workflow and CAD fixture drawing."}
        payload.update(overrides)
        return capabilities.build_capability_plan(payload)

    def test_catalog_exposes_requested_creation_and_automation_options(self):
        self.assertIn("workflow_automation", capabilities.CAPABILITY_CATALOG)
        self.assertIn("browser_automation", capabilities.CAPABILITY_CATALOG)
        self.assertIn("desktop_system_automation", capabilities.CAPABILITY_CATALOG)
        self.assertIn("cad_design_adaptation", capabilities.CAPABILITY_CATALOG)
        self.assertIn("plant_program_retrieval", capabilities.CAPABILITY_CATALOG)
        self.assertIn("from_scratch_creator", capabilities.CAPABILITY_CATALOG)
        self.assertIn("visual_reverse_engineering", capabilities.CAPABILITY_CATALOG)

    def test_browser_requests_are_classified_but_not_executable(self):
        plan = capabilities.build_capability_plan({"description": "Automate a browser portal and web application."})
        self.assertIn("browser_automation", plan["requested_capabilities"])
        self.assertFalse(plan["execution_enabled"])
        self.assertFalse(plan["deployment_enabled"])

    def test_image_reference_enables_visual_creator_plan_but_not_live_vision(self):
        plan = self.plan(source_mode="image_reference")
        self.assertIn("visual_reverse_engineering", plan["requested_capabilities"])
        self.assertFalse(plan["capability_readiness"]["model_backed_image_analysis"])
        self.assertFalse(plan["execution_enabled"])

    def test_technical_specification_creates_design_path(self):
        plan = self.plan(source_mode="technical_specification", requested_outputs=["STEP", "DXF"])
        self.assertIn("technical_specification_to_design", plan["requested_capabilities"])
        self.assertEqual(plan["requested_outputs"], ["STEP", "DXF"])

    def test_plant_work_is_simulation_first_and_never_live_control(self):
        plan = capabilities.build_capability_plan({"description": "Automate a factory PLC and SCADA system"})
        self.assertIn("industrial_automation", plan["requested_capabilities"])
        self.assertTrue(any("offline simulator" in phase for phase in plan["phases"]))
        self.assertIn("Qualified controls-engineer and site safety approval", plan["required_approvals"])
        self.assertFalse(plan["capability_readiness"]["plant_write_access"])
        self.assertFalse(plan["physical_control_enabled"])

    def test_workflow_and_cad_requests_are_classified(self):
        plan = self.plan()
        self.assertIn("workflow_automation", plan["requested_capabilities"])
        self.assertIn("cad_design_adaptation", plan["requested_capabilities"])
        self.assertIn("artifact_export", plan["requested_capabilities"])

    def test_unsupported_output_format_is_rejected(self):
        with self.assertRaises(capabilities.CapabilityRequestError):
            self.plan(requested_outputs=["EXE"])

    def test_credentials_are_rejected(self):
        with self.assertRaisesRegex(capabilities.CapabilityRequestError, "credentials"):
            self.plan(description="Connect with api_key=abc123")

    def test_credentials_are_rejected_in_target_system_labels(self):
        with self.assertRaisesRegex(capabilities.CapabilityRequestError, "credentials"):
            self.plan(target_systems=["api_key=abc123"])

    def test_invalid_source_mode_is_rejected(self):
        with self.assertRaises(capabilities.CapabilityRequestError):
            self.plan(source_mode="arbitrary_upload")

    def test_collective_learning_is_opt_in_and_deidentified(self):
        plan = self.plan()
        self.assertEqual(plan["learning"]["mode"], "private_by_default")
        self.assertFalse(plan["learning"]["raw_customer_files_or_credentials_shared"])

    def test_execution_and_deployment_are_always_disabled(self):
        plan = self.plan()
        self.assertFalse(plan["execution_enabled"])
        self.assertFalse(plan["deployment_enabled"])
        self.assertFalse(plan["capability_readiness"]["artifact_generation"])
        self.assertFalse(plan["capability_readiness"]["artifact_download"])

    def test_credential_screening_handles_repeated_private_key_markers(self):
        hostile = ("-----BEGIN " * 2000) + ("PRIVATE KEY-----" * 2000)
        with self.assertRaises(capabilities.CapabilityRequestError):
            capabilities.build_capability_plan({"description": hostile})

    def test_label_secret_detection_rejects_stripe_secret_key(self):
        with self.assertRaises(capabilities.CapabilityRequestError):
            self.plan(target_systems=["sk_live_" + "A" * 32])

    def test_credential_screening_does_not_reject_ordinary_text(self):
        plan = capabilities.build_capability_plan({"description": "Create a password reset help article"})
        self.assertEqual(plan["status"], "draft_for_review")


if __name__ == "__main__":
    unittest.main()
