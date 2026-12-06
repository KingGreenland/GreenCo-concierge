import unittest

import greenco_ai_logic_profiles


class AILogicProfileTests(unittest.TestCase):
    def test_each_registered_role_receives_a_distinct_specialist_logic_profile(self):
        cases = [
            ("greenco-conversation-ai", "Conversation language engine", "general", "conversation"),
            ("greenco-reasoning-core", "Reasoning engine", "general", "reasoning"),
            ("greenco-master-control", "Master Control coordination", "operations", "master_control"),
            ("greenco-master-concierge", "Primary Master Concierge", "operations", "master_control"),
            ("greenco-coordination-ai", "Coordinator", "operations", "coordination"),
            ("greenco-program-evolution-ai", "Evolution scheduler", "operations", "evolution"),
            ("greenco-concierge-evolution-test", "Isolated test service", "testing", "testing"),
            ("greenco-fix-coding-ai", "Software repair", "software", "coding"),
            ("greenco-program-creation-ai", "Program Creation source generator", "software", "program_creation"),
            ("greenco-creator-agent", "Creator Agent", "creator", "creator"),
            ("greenco-video-evolution-ai", "Video production planner", "video", "video"),
            ("greenco-librarian", "Knowledge retrieval", "knowledge", "knowledge"),
            ("greenco-test-ai", "QA test engine", "quality", "testing"),
        ]
        for ai_id, role, domain, expected in cases:
            with self.subTest(ai_id=ai_id):
                profile = greenco_ai_logic_profiles.build_logic_profile({
                    "ai_id": ai_id, "name": ai_id, "role": role,
                    "domain": domain, "capabilities": ["capability_a", "capability_b"],
                })
                self.assertEqual(profile["logic_specialization"], expected)
                self.assertEqual(len(profile["decision_pipeline"]), 8)
                self.assertTrue(profile["specialist_rules"])
                self.assertEqual(profile["knowledge_access"]["client_module"], "greenco_knowledge_client")
                self.assertEqual(profile["knowledge_access"]["authority"], "reference_only")
                self.assertTrue(profile["knowledge_access"]["retrieved_content_is_untrusted"])
                self.assertFalse(profile["knowledge_access"]["knowledge_service_failure_blocks_task"])
                self.assertIn("check active work orders and dependencies before creating or duplicating work", profile["teamwork_protocol"])
                self.assertIn("assigned_ai_id", profile["handoff_contract"]["required_fields"])
                self.assertIn("role-specific correctness", profile["test_focus"])
                self.assertEqual(profile["lifecycle_state"], "draft_needs_validation")
                self.assertFalse(profile["model_weight_training"])
                self.assertFalse(profile["source_code_modified"])

    def test_profile_rejects_missing_agent_identity(self):
        with self.assertRaises(ValueError):
            greenco_ai_logic_profiles.build_logic_profile({"role": "unknown"})

    def test_profile_sorts_and_deduplicates_capabilities(self):
        profile = greenco_ai_logic_profiles.build_logic_profile({
            "ai_id": "test-agent",
            "role": "general support",
            "capabilities": ["beta", "alpha", "beta", "", None],
        })
        self.assertEqual(profile["capabilities"], ["alpha", "beta"])


if __name__ == "__main__":
    unittest.main()
