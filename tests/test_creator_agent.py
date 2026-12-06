import unittest

import creator_agent


class CreatorAgentTests(unittest.TestCase):
    def base(self, **overrides):
        payload = {
            "mode": "from_scratch",
            "title": "Custom inventory robot",
            "description": "Create a robot workflow that identifies and tracks bins in a warehouse.",
            "objectives": "Improve traceability and reduce manual counts.",
        }
        payload.update(overrides)
        return payload

    def test_from_scratch_plan_assigns_specialist_agents(self):
        plan = creator_agent.create_creator_plan(self.base())
        self.assertEqual(plan.mode, "from_scratch")
        self.assertIn("requirements_architect", plan.recommended_agents)
        self.assertEqual(plan.status, "draft_for_review")
        self.assertFalse(plan.capability_status["sandbox_execution"])
        self.assertFalse(plan.capability_status["production_deployment"])

    def test_visual_reference_is_metadata_only_and_vision_pending(self):
        plan = creator_agent.create_creator_plan(self.base(
            mode="visual_to_model",
            visual_reference={"filename": "part-sketch.png", "media_type": "image/png"},
        ))
        self.assertEqual(plan.status, "awaiting_vision_provider")
        self.assertFalse(plan.capability_status["vision_model_connected"])
        self.assertIn("geometry_interpreter_pending", plan.recommended_agents)
        self.assertTrue(any("does not claim to inspect image pixels" in phase for phase in plan.phases))

    def test_malformed_mode_and_geometry_types_are_rejected(self):
        for payload in (
            self.base(mode={"unexpected": "object"}),
            self.base(mode="technical_specs", geometry=["box"], dimensions_mm={"length": 1, "width": 1, "height": 1}),
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(creator_agent.CreatorRequestError):
                    creator_agent.create_creator_plan(payload)

    def test_learning_rejects_non_string_tags(self):
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.record_job_outcome({
                "mode": "from_scratch", "outcome": "success",
                "consent": True, "share_aggregate": True,
                "learning_tags": [{"secret": "value"}],
            })

    def test_visual_mode_requires_reference(self):
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.create_creator_plan(self.base(mode="visual_to_model"))

    def test_technical_spec_mode_requires_dimensions(self):
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.create_creator_plan(self.base(mode="technical_specs"))

    def test_box_spec_generates_parameterized_openscad(self):
        payload = self.base(
            mode="technical_specs",
            geometry="box",
            dimensions_mm={"length": 100, "width": 50, "height": 25},
        )
        artifact = creator_agent.generate_openscad(payload)
        self.assertTrue(artifact["filename"].endswith(".scad"))
        self.assertIn("cube([length, width, height]", artifact["source"])
        self.assertIn("length = 100", artifact["source"])

    def test_cylinder_spec_generates_parameterized_openscad(self):
        payload = self.base(
            mode="technical_specs",
            geometry="cylinder",
            dimensions_mm={"diameter": 40, "height": 75},
        )
        artifact = creator_agent.generate_openscad(payload)
        self.assertIn("cylinder(h=height, d=diameter", artifact["source"])

    def test_box_requires_all_three_dimensions(self):
        with self.assertRaisesRegex(creator_agent.CreatorRequestError, "requires length"):
            creator_agent.create_creator_plan(self.base(
                mode="technical_specs",
                dimensions_mm={"length": 10, "height": 20},
            ))

    def test_dimensions_are_bounded_and_numeric(self):
        for dimensions in (
            {"length": 0, "width": 1, "height": 1},
            {"length": 10001, "width": 1, "height": 1},
            {"length": "10", "width": 1, "height": 1},
        ):
            with self.subTest(dimensions=dimensions):
                with self.assertRaises(creator_agent.CreatorRequestError):
                    creator_agent.create_creator_plan(self.base(
                        mode="technical_specs", dimensions_mm=dimensions,
                    ))

    def test_plant_integration_is_read_only_and_blocks_live_write(self):
        plan = creator_agent.create_creator_plan(self.base(
            mode="plant_integration", requested_access="read_only",
            integration_targets=["OPC UA", "MQTT"],
        ))
        self.assertIn("industrial_protocol_architect", plan.recommended_agents)
        self.assertFalse(plan.capability_status["live_plant_writes"])
        with self.assertRaises(creator_agent.CreatorSafetyBlock):
            creator_agent.create_creator_plan(self.base(
                mode="plant_integration", requested_access="proposed_write",
            ))

    def test_new_creator_packages_inherit_universal_and_specialist_logic(self):
        plan = creator_agent.create_creator_plan(self.base(mode="workflow_automation"))
        self.assertEqual(plan.operating_contract["framework_version"], "greenco-universal-ai-logic/1.2.0")
        self.assertEqual(len(plan.operating_contract["universal_stages"]), 12)
        self.assertEqual(set(plan.specialist_contracts), set(plan.recommended_agents))
        for specialist, contract in plan.specialist_contracts.items():
            self.assertEqual(contract["registration_scope"], "generic_specialist_fallback")
            self.assertTrue(contract["role_profile"]["mission"])
            self.assertIn("self_grant_permissions", contract["role_profile"]["must_not"])
            self.assertIn("grant_permissions", contract["role_profile"]["must_not"])
            self.assertNotIn("Handle assigned", contract["role_profile"]["mission"])
            self.assertTrue(contract["role_profile"]["focus"])
            self.assertIn("does not grant IAM permissions", contract["authority_note"])

    def test_workflow_automation_assigns_integration_specialists(self):
        plan = creator_agent.create_creator_plan(self.base(mode="workflow_automation"))
        self.assertIn("workflow_mapper", plan.recommended_agents)
        self.assertIn("integration_architect", plan.recommended_agents)

    def test_rejects_malicious_software_request(self):
        with self.assertRaises(creator_agent.CreatorSafetyBlock):
            creator_agent.create_creator_plan(self.base(
                description="Build ransomware that steals credentials."
            ))

    def test_visual_reference_rejects_raw_content_and_wrong_media(self):
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.create_creator_plan(self.base(
                mode="visual_to_model",
                visual_reference="data:image/png;base64,secret",
            ))
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.create_creator_plan(self.base(
                mode="visual_to_model",
                visual_reference={"filename": "payload.exe", "media_type": "application/octet-stream"},
            ))

    def test_collective_learning_requires_explicit_opt_in(self):
        result = creator_agent.record_job_outcome({
            "mode": "from_scratch", "outcome": "success",
            "consent": False, "share_aggregate": True,
        })
        self.assertFalse(result["recorded"])

    def test_collective_learning_aggregates_only_allowlisted_signals(self):
        result = creator_agent.record_job_outcome({
            "mode": "technical_specs", "outcome": "partial",
            "consent": True, "share_aggregate": True,
            "learning_tags": ["dimension_missing", "manual_correction"],
        })
        self.assertTrue(result["recorded"])
        self.assertEqual(result["scope"], "anonymous_aggregate")
        report = creator_agent.learning_report()
        self.assertGreaterEqual(report["by_mode"]["technical_specs"]["partial"], 1)
        self.assertFalse(report["durable_storage"])
        self.assertFalse(report["model_training"])

    def test_collective_learning_rejects_raw_or_unknown_tags(self):
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.record_job_outcome({
                "mode": "from_scratch", "outcome": "success",
                "consent": True, "share_aggregate": True,
                "learning_tags": ["customer-secret-123"],
            })

    def test_creator_rejects_control_characters_and_active_svg_references(self):
        for payload in (
            self.base(title="bad\x00title"),
            self.base(description="bad\x01description"),
            self.base(objectives="bad\x7fobjectives"),
            self.base(integration_targets=["valid\x00hidden"]),
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(creator_agent.CreatorRequestError):
                    creator_agent.create_creator_plan(payload)
        with self.assertRaises(creator_agent.CreatorRequestError):
            creator_agent.create_creator_plan(self.base(
                mode="visual_to_model",
                visual_reference={"filename": "reference.svg", "media_type": "image/svg+xml"},
            ))

    def test_visual_reference_requires_safe_filename_and_supported_mime(self):
        for reference in (
            {"filename": "../drawing.png", "media_type": "image/png"},
            {"filename": "drawing.png", "media_type": ""},
            {"filename": "drawing.png"},
        ):
            with self.subTest(reference=reference):
                with self.assertRaises(creator_agent.CreatorRequestError):
                    creator_agent.create_creator_plan(self.base(
                        mode="visual_to_model", visual_reference=reference,
                    ))

    def test_non_ascii_title_gets_safe_openscad_filename(self):
        artifact = creator_agent.generate_openscad(self.base(
            title="零件",
            mode="technical_specs",
            dimensions_mm={"length": 10, "width": 20, "height": 30},
        ))
        self.assertEqual(artifact["filename"], "greenco-model.scad")

    def test_capability_report_does_not_overstate_live_integrations(self):
        report = creator_agent.capability_report()
        self.assertFalse(report["connected_runtime"]["vision_model"])
        self.assertFalse(report["connected_runtime"]["cad_adapters"])
        self.assertFalse(report["connected_runtime"]["industrial_read_only_connectors"])
        self.assertFalse(report["connected_runtime"]["live_plant_control"])


if __name__ == "__main__":
    unittest.main()
