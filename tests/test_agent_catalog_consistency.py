import unittest

import greenco_ai_knowledge_draw_points
import greenco_ai_logic_profiles
import greenco_ai_registry


class AgentCatalogConsistencyTests(unittest.TestCase):
    def test_every_registered_core_agent_has_a_logic_profile_and_knowledge_draw_point(self):
        from greenco_agent_communication import CLONE_AGENT_IDS
        agents = [
            agent for agent in greenco_ai_registry.CORE_AI_COMPONENTS
            if agent["ai_id"] in CLONE_AGENT_IDS
        ]
        self.assertEqual(len(agents), 11)
        self.assertTrue({"greenco-master-control", "greenco-coordination-ai"}.isdisjoint(
            greenco_ai_knowledge_draw_points.AGENT_DRAW_POINTS
        ))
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


if __name__ == "__main__":
    unittest.main()
