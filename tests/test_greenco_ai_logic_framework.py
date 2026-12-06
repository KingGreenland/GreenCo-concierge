import unittest

import greenco_ai_logic_framework as framework
import greenco_ai_knowledge_draw_points as draw


class UniversalAILogicFrameworkTests(unittest.TestCase):
    def test_all_registered_agents_receive_universal_and_role_specific_contracts(self):
        self.assertEqual(set(draw.AGENT_DRAW_POINTS), set(framework.ROLE_PROFILES))
        for ai_id in draw.AGENT_DRAW_POINTS:
            contract = framework.build_operating_contract(ai_id)
            self.assertEqual(contract["framework_version"], framework.VERSION)
            self.assertEqual(contract["registration_scope"], "registered_role")
            self.assertEqual(len(contract["universal_stages"]), 12)
            self.assertTrue(contract["role_profile"]["mission"])
            self.assertTrue(contract["universal_sight"]["visible_system_metadata"])
            self.assertIn("does not grant IAM permissions", contract["authority_note"])

    def test_unknown_dynamic_role_gets_constrained_generic_profile(self):
        contract = framework.build_operating_contract(
            "greenco-dynamic-worker-42", role_name="Temporary Research Worker"
        )
        self.assertEqual(contract["registration_scope"], "generic_specialist_fallback")
        self.assertEqual(contract["role_profile"]["role"], "Temporary Research Worker")
        self.assertIn("self_grant_permissions", contract["role_profile"]["must_not"])

    def test_contract_is_detached_from_global_profile(self):
        contract = framework.build_operating_contract("greenco-master-concierge")
        contract["role_profile"]["focus"].append("unapproved")
        self.assertNotIn(
            "unapproved",
            framework.build_operating_contract("greenco-master-concierge")["role_profile"]["focus"],
        )

    def test_draw_point_embeds_framework_contract(self):
        point = draw.draw_point_for("greenco-librarian")
        self.assertEqual(point["operating_contract"]["ai_id"], "greenco-librarian")
        self.assertEqual(point["operating_contract"]["role_profile"]["role"],
                         "AI Librarian / knowledge administration")
        self.assertEqual(len(point["operating_contract"]["universal_stages"]), 12)


if __name__ == "__main__":
    unittest.main()
