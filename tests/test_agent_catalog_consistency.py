import unittest

import greenco_ai_knowledge_draw_points
import greenco_ai_logic_profiles
import greenco_ai_registry


class AgentCatalogConsistencyTests(unittest.TestCase):
    def test_every_registered_core_agent_has_a_logic_profile_and_knowledge_draw_point(self):
        agents = greenco_ai_registry.CORE_AI_COMPONENTS
        self.assertEqual(len(agents), 14)
        seen = set()
        for agent in agents:
            ai_id = agent["ai_id"]
            with self.subTest(ai_id=ai_id):
                self.assertNotIn(ai_id, seen)
                seen.add(ai_id)
                profile = greenco_ai_logic_profiles.build_logic_profile(agent)
                draw_point = greenco_ai_knowledge_draw_points.draw_point_for(ai_id)
                self.assertTrue(profile["specialist_rules"])
                self.assertTrue(draw_point["topics"])
                self.assertTrue(draw_point["starter_queries"])
                self.assertEqual(profile["ai_id"], ai_id)
                self.assertEqual(draw_point["ai_id"], ai_id)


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
