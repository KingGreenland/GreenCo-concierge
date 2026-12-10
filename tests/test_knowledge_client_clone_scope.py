import unittest

import greenco_knowledge_client as client


class CloneKnowledgeRoutingTests(unittest.TestCase):
    def test_master_bound_roles_are_rejected_as_requested_draw_points(self):
        for ai_id in ("greenco-master-control", "greenco-coordination-ai", "greenco-master-concierge"):
            with self.subTest(ai_id=ai_id):
                with self.assertRaises(client.KnowledgeClientError):
                    client.resolve_agent_id("general", ai_id)

    def test_domain_defaults_never_resolve_to_master_bound_roles(self):
        for domain in client.DOMAIN_AGENT_DEFAULTS:
            with self.subTest(domain=domain):
                resolved = client.resolve_agent_id(domain)
                self.assertNotIn(resolved, {
                    "greenco-master-control",
                    "greenco-coordination-ai",
                    "greenco-master-concierge",
                })

    def test_security_and_finance_domains_route_to_clone_analysis_agent(self):
        self.assertEqual(client.resolve_agent_id("security"), "greenco-reasoning-core")
        self.assertEqual(client.resolve_agent_id("finance"), "greenco-reasoning-core")
        self.assertEqual(client.resolve_agent_id("payments"), "greenco-reasoning-core")


if __name__ == "__main__":
    unittest.main()
