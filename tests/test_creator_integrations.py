import unittest

import creator_integrations


class CreatorIntegrationRegistryTests(unittest.TestCase):
    def test_catalog_lists_cad_workflow_and_industrial_connectors(self):
        catalog = creator_integrations.list_adapters()
        ids = {item["adapter_id"] for item in catalog}
        self.assertIn("autocad", ids)
        self.assertIn("freecad", ids)
        self.assertIn("http_rest", ids)
        self.assertIn("opc_ua", ids)
        self.assertIn("vision_provider", ids)
        self.assertIn("browser_automation", ids)
        self.assertFalse(creator_integrations.get_adapter("browser_automation").connected)

    def test_only_local_openscad_source_export_is_connected(self):
        self.assertTrue(creator_integrations.get_adapter("openscad").connected)
        self.assertFalse(creator_integrations.get_adapter("autocad").connected)
        with self.assertRaises(creator_integrations.AdapterUnavailable):
            creator_integrations.require_connected_adapter("autocad", "prepare_script")

    def test_industrial_read_requires_owner_approval_and_connector_is_not_yet_active(self):
        with self.assertRaises(PermissionError):
            creator_integrations.authorize_industrial_operation("opc_ua", "read_snapshot")
        with self.assertRaises(creator_integrations.AdapterUnavailable):
            creator_integrations.authorize_industrial_operation(
                "opc_ua", "read_snapshot", owner_approved=True
            )

    def test_live_plant_writes_are_blocked_even_with_owner_approval(self):
        for operation in ("write", "write_program", "download_to_plc", "start", "stop", "reset"):
            with self.subTest(operation=operation):
                with self.assertRaises(creator_integrations.LivePlantWriteBlocked):
                    creator_integrations.authorize_industrial_operation(
                        "opc_ua", operation, owner_approved=True
                    )

    def test_unknown_adapter_is_rejected(self):
        with self.assertRaises(creator_integrations.AdapterUnavailable):
            creator_integrations.authorize_industrial_operation("unknown", "read_snapshot")

    def test_industrial_authorization_rejects_malformed_operations_and_truthy_strings(self):
        with self.assertRaises(creator_integrations.AdapterUnavailable):
            creator_integrations.authorize_industrial_operation("opc_ua", ["read_snapshot"], owner_approved=True)
        with self.assertRaises(PermissionError):
            creator_integrations.authorize_industrial_operation("opc_ua", "read_snapshot", owner_approved="true")

    def test_capability_status_does_not_claim_plant_control(self):
        status = creator_integrations.capability_status()
        self.assertFalse(status["industrial_read_connectors_connected"])
        self.assertFalse(status["browser_automation_connected"])
        self.assertFalse(status["browser_isolated_worker_connected"])
        self.assertFalse(status["live_plant_writes_enabled"])
        self.assertFalse(status["safety_controller_access_enabled"])


if __name__ == "__main__":
    unittest.main()
