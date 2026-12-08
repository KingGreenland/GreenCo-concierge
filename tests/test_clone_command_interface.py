import sys
import types
import unittest
from unittest.mock import patch

from clone_command_interface import (
    CLONE_LOG_SYSTEM_IDS, CLONE_SERVICE_ID, InterfaceError,
    InterfaceUnauthorized, authorize, command_allowlist, execute, runtime_identity,
)


class CloneInterfaceTests(unittest.TestCase):
    def test_identity_is_bound_to_clone_service_id(self):
        self.assertTrue(runtime_identity({"RENDER_SERVICE_ID": CLONE_SERVICE_ID})["is_clone"])
        self.assertFalse(runtime_identity({"RENDER_SERVICE_ID": "srv-master"})["is_clone"])

    def test_service_name_alone_cannot_impersonate_clone(self):
        identity = runtime_identity({"RENDER_SERVICE_NAME": "greenco-concierge-evolution-test"})
        self.assertFalse(identity["is_clone"])
        self.assertIsNone(identity["service_id"])

    def test_missing_service_name_is_derived_only_from_exact_service_id(self):
        identity = runtime_identity({"RENDER_SERVICE_ID": CLONE_SERVICE_ID})
        self.assertTrue(identity["is_clone"])
        self.assertEqual(identity["service_name"], "greenco-concierge-evolution-test")

    def test_no_master_fallback_is_advertised(self):
        identity = runtime_identity({"RENDER_SERVICE_ID": CLONE_SERVICE_ID})
        self.assertFalse(identity["master_target_configured"])
        self.assertFalse(identity["fallback_target_configured"])

    def test_authentication_rejects_non_clone(self):
        with self.assertRaises(InterfaceUnauthorized):
            authorize({"Authorization": "Bearer " + "x" * 40},
                      {"RENDER_SERVICE_ID": "srv-not-clone", "GREENCO_CLONE_INTERFACE_TOKEN": "x" * 40})

    def test_authentication_requires_long_secret_and_exact_match(self):
        env = {"RENDER_SERVICE_ID": CLONE_SERVICE_ID, "GREENCO_CLONE_INTERFACE_TOKEN": "s" * 40}
        self.assertTrue(authorize({"Authorization": "Bearer " + "s" * 40}, env)["is_clone"])
        with self.assertRaises(InterfaceUnauthorized):
            authorize({"Authorization": "Bearer " + "z" * 40}, env)

    def test_command_allowlist_rejects_unknown_commands(self):
        self.assertEqual(len(command_allowlist()), 6)
        with self.assertRaises(InterfaceError):
            execute("resume_master")

    def test_status_uses_read_only_database_connection(self):
        from contextlib import contextmanager
        calls = []
        class FakeConnection:
            def execute(self, statement):
                calls.append(statement)
        @contextmanager
        def read_only_connection():
            yield FakeConnection()
        fake_database = types.SimpleNamespace(read_only_connection=read_only_connection)
        with patch.dict(sys.modules, {"database": fake_database}):
            result = execute("get_status")
        self.assertTrue(result["database_connected"])
        self.assertEqual(calls, ["SELECT 1"])

    def test_master_concierge_is_not_in_clone_log_allowlist(self):
        self.assertNotIn("greenco-master-concierge", CLONE_LOG_SYSTEM_IDS)
        fake = types.SimpleNamespace(
            read_events=lambda *args, **kwargs: [],
            verify_chain=lambda *args, **kwargs: {"verified": True, "checked": 0},
        )
        with patch.dict(sys.modules, {"greenco_operational_log": fake}):
            with self.assertRaises(InterfaceError):
                execute("get_operating_logs", {"agent_id": "greenco-master-concierge"})

    def test_operating_log_command_uses_hash_chain(self):
        fake = types.SimpleNamespace(
            read_events=lambda system_id, limit: [{"system_id": system_id, "event_type": "agent.started"}],
            verify_chain=lambda system_id, limit: {"verified": True, "checked": 1, "system_id": system_id},
        )
        with patch.dict(sys.modules, {"greenco_operational_log": fake}):
            result = execute("get_operating_logs", {"agent_id": "greenco-librarian", "limit": 5})
        self.assertEqual(result["log_scope"], "hash_chained_clone_operational_events")
        self.assertTrue(result["chain_verification"]["verified"])

    def test_work_order_requires_valid_domain_and_objective(self):
        with self.assertRaises(InterfaceError):
            execute("submit_work_order", {"domain": "operations", "objective": "bad"})
        with self.assertRaises(InterfaceError):
            execute("submit_work_order", {"domain": "research", "objective": ""})


if __name__ == "__main__":
    unittest.main()
