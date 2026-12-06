import os
import unittest
from unittest.mock import patch

from find_me import directory, profiles
from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS


class FindMeConfigurationTests(unittest.TestCase):
    def test_unconfigured_directory_fails_closed_without_database_access(self):
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": "",
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "",
            "GREENCO_FIND_ME_DATABASE_ID": "",
        }, clear=False):
            status = directory.configuration_status()
        self.assertFalse(status["configured"])
        self.assertEqual(status["status"], "not_configured")

    def test_shared_application_database_is_rejected(self):
        dsn = "postgresql://u:p@dpg-findme-123.ohio-postgres.render.com/findme"
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": dsn,
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "dpg-findme-123",
            "GREENCO_FIND_ME_DATABASE_ID": "dpg-findme-123",
            "DATABASE_URL": dsn,
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "must not reuse"):
                directory._database_config()

    def test_resource_id_must_match_database_host(self):
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": "postgresql://u:p@dpg-other.ohio-postgres.render.com/findme",
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "dpg-findme-123",
            "GREENCO_FIND_ME_DATABASE_ID": "dpg-findme-123",
            "DATABASE_URL": "postgresql://u:p@dpg-app.ohio-postgres.render.com/app",
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "does not prove"):
                directory._database_config()

    def test_protected_shared_resource_is_rejected(self):
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": "postgresql://u:p@dpg-dc8464h5efls73a8u210-a.ohio-postgres.render.com/findme",
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "dpg-dc8464h5efls73a8u210-a",
            "GREENCO_FIND_ME_DATABASE_ID": "dpg-dc8464h5efls73a8u210-a",
            "DATABASE_URL": "postgresql://u:p@dpg-app.ohio-postgres.render.com/app",
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "Protected shared"):
                directory._database_config()


class FindMeProfileTests(unittest.TestCase):
    def test_every_registered_ai_has_exactly_one_find_me_profile(self):
        self.assertEqual(set(profiles.PROFILES), set(AGENT_DRAW_POINTS))
        self.assertEqual(len(profiles.PROFILES), 13)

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
