import unittest
from clone_command_interface import (
    CLONE_SERVICE_ID, InterfaceError, InterfaceUnauthorized,
    authorize, execute, runtime_identity,
)


class CloneInterfaceTests(unittest.TestCase):
    def test_identity_is_bound_to_clone_service_id(self):
        self.assertTrue(runtime_identity({"RENDER_SERVICE_ID": CLONE_SERVICE_ID})["is_clone"])
        self.assertFalse(runtime_identity({"RENDER_SERVICE_ID": "srv-master"} )["is_clone"])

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
        with self.assertRaises(InterfaceError):
            execute("resume_master")

    def test_work_order_requires_valid_domain_and_objective(self):
        with self.assertRaises(InterfaceError):
            execute("submit_work_order", {"domain": "operations", "objective": "bad"})
        with self.assertRaises(InterfaceError):
            execute("submit_work_order", {"domain": "research", "objective": ""})


if __name__ == "__main__":
    unittest.main()
