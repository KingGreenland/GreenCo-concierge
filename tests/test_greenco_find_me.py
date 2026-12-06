import os
import unittest
from unittest.mock import patch

from find_me import directory, profiles, runtime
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
            "DATABASE_URL": "postgresql://u:p@dpg-findme-123.ohio-postgres.render.com/app",
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "separate database resource"):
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

    def test_runtime_registration_is_disabled_without_owner_opt_in(self):
        with patch("find_me.runtime.register_known_agent") as register:
            result = runtime.register_runtime_agents({
                "GREENCO_FIND_ME_REGISTRATION_ENABLED": "false",
            })
        self.assertEqual(result["status"], "disabled")
        register.assert_not_called()

    def test_runtime_registration_requires_dedicated_database_and_approved_metadata(self):
        with patch("find_me.runtime.directory.configuration_status",
                   return_value={"configured": False, "reason": "not configured"}):
            result = runtime.register_runtime_agents({
                "GREENCO_FIND_ME_REGISTRATION_ENABLED": "true",
                "RENDER_SERVICE_ID": "srv-test",
                "GREENCO_FIND_ME_TENANT_SCOPE": "greenco-test",
                "GREENCO_FIND_ME_APPROVED_CHANNEL_ID": "approved-channel",
            })
        self.assertEqual(result["status"], "not_configured")
        self.assertEqual(result["registered"], 0)

    def test_runtime_registration_registers_all_13_only_after_explicit_gates(self):
        env = {
            "GREENCO_FIND_ME_REGISTRATION_ENABLED": "true",
            "RENDER_SERVICE_ID": "srv-test",
            "GREENCO_FIND_ME_TENANT_SCOPE": "greenco-test",
            "GREENCO_FIND_ME_APPROVED_CHANNEL_ID": "approved-channel",
        }
        with patch("find_me.runtime.directory.configuration_status",
                   return_value={"configured": True}), \
             patch("find_me.runtime.register_known_agent") as register:
            result = runtime.register_runtime_agents(env)
        self.assertEqual(result["status"], "registered")
        self.assertEqual(result["registered"], 13)
        self.assertEqual(register.call_count, 13)
        self.assertEqual(result["presence"], "registration_only_no_heartbeat_or_contact_proven")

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


@unittest.skipUnless(
    directory.configuration_status()["configured"],
    "Dedicated Find Me database is not configured for this test run",
)
class FindMePostgresAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory.ensure_schema()

    def setUp(self):
        import uuid
        self.ai_id = "greenco-findme-test-" + uuid.uuid4().hex
        self.service_id = "srv-findme-acceptance"
        self.tenant = "greenco-findme-acceptance"
        self.channel = "internal-findme-acceptance"

    def test_register_heartbeat_discover_and_revoke(self):
        created = directory.register_agent(
            ai_id=self.ai_id,
            display_name="Find Me Acceptance Worker",
            role_name="Acceptance Worker",
            module_ref="tests/test_greenco_find_me.py",
            service_id=self.service_id,
            tenant_scope=self.tenant,
            approved_channel_id=self.channel,
            declared_capabilities=["acceptance_test"],
        )
        self.assertTrue(created["created"])
        heartbeat = directory.record_heartbeat(
            ai_id=self.ai_id,
            authenticated_service_id=self.service_id,
            tenant_scope=self.tenant,
            correlation_id="heartbeat-" + self.ai_id,
        )
        self.assertTrue(heartbeat["accepted"])
        found = directory.discover_agents(tenant_scope=self.tenant)
        self.assertTrue(any(row["ai_id"] == self.ai_id for row in found))
        revoked = directory.revoke_agent(ai_id=self.ai_id, note="Acceptance test complete")
        self.assertTrue(revoked["revoked"])
        found_after_revoke = directory.discover_agents(tenant_scope=self.tenant)
        self.assertFalse(any(row["ai_id"] == self.ai_id for row in found_after_revoke))

    def test_identity_conflict_is_rejected_without_overwriting_existing_owner(self):
        directory.register_agent(
            ai_id=self.ai_id,
            display_name="Original Worker",
            role_name="Acceptance Worker",
            module_ref="tests/test_greenco_find_me.py",
            service_id=self.service_id,
            tenant_scope=self.tenant,
            approved_channel_id=self.channel,
            declared_capabilities=["acceptance_test"],
        )
        with self.assertRaisesRegex(directory.FindMeError, "Identity conflict quarantined"):
            directory.register_agent(
                ai_id=self.ai_id,
                display_name="Spoofed Worker",
                role_name="Different Role",
                module_ref="untrusted.py",
                service_id="srv-untrusted",
                tenant_scope=self.tenant,
                approved_channel_id=self.channel,
                declared_capabilities=["admin"],
            )
        with directory._connect() as conn:
            row = conn.execute(
                "SELECT display_name, role_name, service_id FROM find_me_agents WHERE ai_id=%s",
                (self.ai_id,),
            ).fetchone()
        self.assertEqual(row["display_name"], "Original Worker")
        self.assertEqual(row["service_id"], self.service_id)
        self.assertEqual(row["role_name"], "Acceptance Worker")

    def test_heartbeat_rejects_service_identity_mismatch(self):
        directory.register_agent(
            ai_id=self.ai_id,
            display_name="Heartbeat Worker",
            role_name="Acceptance Worker",
            module_ref="tests/test_greenco_find_me.py",
            service_id=self.service_id,
            tenant_scope=self.tenant,
            approved_channel_id=self.channel,
            declared_capabilities=["acceptance_test"],
        )
        with self.assertRaisesRegex(directory.FindMeError, "identity or tenant scope mismatch"):
            directory.record_heartbeat(
                ai_id=self.ai_id,
                authenticated_service_id="srv-spoofed",
                tenant_scope=self.tenant,
                correlation_id="spoofed-heartbeat",
            )


if __name__ == "__main__":
    unittest.main()
