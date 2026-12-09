import unittest

import greenco_ai_knowledge_draw_points
import greenco_ai_logic_profiles
import greenco_ai_registry
from greenco_agent_tester import SERVICE_TESTER_PROFILES


class AgentCatalogConsistencyTests(unittest.TestCase):
    def test_every_clone_agent_has_a_knowledge_draw_point_and_core_agents_have_logic_profiles(self):
        clone_ids = set(SERVICE_TESTER_PROFILES)
        self.assertEqual(len(clone_ids), 13)
        self.assertEqual(clone_ids, set(greenco_ai_knowledge_draw_points.AGENT_DRAW_POINTS))
        for ai_id in clone_ids:
            with self.subTest(ai_id=ai_id):
                draw_point = greenco_ai_knowledge_draw_points.draw_point_for(ai_id)
                self.assertTrue(draw_point["topics"])
                self.assertTrue(draw_point["starter_queries"])
        for agent in greenco_ai_registry.CORE_AI_COMPONENTS:
            ai_id = agent["ai_id"]
            if ai_id not in clone_ids:
                continue
            with self.subTest(core_clone_ai_id=ai_id):
                profile = greenco_ai_logic_profiles.build_logic_profile(agent)
                self.assertTrue(profile["specialist_rules"])
                self.assertEqual(profile["ai_id"], ai_id)


    def test_every_core_agent_profile_has_the_shared_operating_and_verification_contract(self):
        required_stages = {
            "intake", "context", "decompose", "constrain",
            "reason", "delegate", "verify", "learn",
        }
        for agent in greenco_ai_registry.CORE_AI_COMPONENTS:
            with self.subTest(ai_id=agent["ai_id"]):
                profile = greenco_ai_logic_profiles.build_logic_profile(agent)
                stages = {row["stage"] for row in profile["decision_pipeline"]}
                self.assertTrue(required_stages.issubset(stages))
                self.assertEqual(profile["knowledge_access"]["client_module"], "greenco_knowledge_client")
                self.assertEqual(profile["handoff_contract"]["completion_rule"],
                                 "verified_evidence_and_acceptance_criteria")
                self.assertFalse(profile["model_weight_training"])
                self.assertFalse(profile["execution_authorized"])
                self.assertFalse(profile["deployment_authorized"])


if __name__ == "__main__":
    unittest.main()
