import unittest
from unittest.mock import patch

from find_me import profiles
from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS


class FindMeProfileTests(unittest.TestCase):
    def test_every_registered_ai_has_exactly_one_find_me_profile(self):
        self.assertEqual(set(profiles.PROFILES), set(AGENT_DRAW_POINTS))
        self.assertEqual(len(profiles.PROFILES), 15)

    def test_known_agent_registration_uses_stable_profile_and_bounded_metadata(self):
        with patch("find_me.profiles.register_agent", return_value={"registered": True}) as register:
            result = profiles.register_known_agent(
                ai_id="greenco-librarian",
                service_id="srv-test-worker",
                tenant_scope="greenco-test",
                approved_channel_id="internal-librarian-channel",
            )
        self.assertTrue(result["registered"])
        args = register.call_args.kwargs
        self.assertEqual(args["role_name"], "Librarian")
        self.assertEqual(args["module_ref"], "librarian_orchestrator.py")
        self.assertIn("knowledge_retrieval", args["declared_capabilities"])

    def test_unknown_ai_identity_is_not_registered(self):
        with patch("find_me.profiles.register_agent") as register:
            with self.assertRaisesRegex(ValueError, "Unknown GreenCo AI identity"):
                profiles.register_known_agent(
                    ai_id="greenco-unverified-agent",
                    service_id="srv-test-worker",
                    tenant_scope="greenco-test",
                    approved_channel_id="internal-channel",
                )
        register.assert_not_called()


if __name__ == "__main__":
    unittest.main()
