import unittest
from unittest.mock import patch

import greenco_clone_mcp_bridge as bridge


GOOD_STATUS = {
    "concierge": {
        "id": bridge.CLONE_ID,
        "service_id": bridge.CLONE_SERVICE_ID,
    },
    "master_concierge_connected": False,
}


class CloneMCPBridgeTests(unittest.TestCase):
    def test_status_checks_clone_identity_and_master_isolation(self):
        with patch.object(bridge, "_request", return_value=GOOD_STATUS):
            result = bridge._call_tool("clone_status", {})
        self.assertFalse(result["isError"])
        self.assertEqual(result["structuredContent"], GOOD_STATUS)

    def test_status_rejects_wrong_clone(self):
        wrong = {
            "concierge": {"id": "master", "service_id": bridge.CLONE_SERVICE_ID},
            "master_concierge_connected": False,
        }
        with patch.object(bridge, "_request", return_value=wrong):
            with self.assertRaisesRegex(RuntimeError, "identity"):
                bridge._call_tool("clone_status", {})

    def test_status_rejects_master_connection(self):
        wrong = {
            "concierge": {"id": bridge.CLONE_ID, "service_id": bridge.CLONE_SERVICE_ID},
            "master_concierge_connected": True,
        }
        with patch.object(bridge, "_request", return_value=wrong):
            with self.assertRaisesRegex(RuntimeError, "isolation"):
                bridge._call_tool("clone_status", {})

    def test_concierge_message_verifies_clone_before_command(self):
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, {"message": "clone reply"}]) as request:
            result = bridge._call_tool("concierge_message", {"message": "Report your status"})
        self.assertEqual(result["structuredContent"]["message"], "clone reply")
        self.assertEqual(request.call_count, 2)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/command")

    def test_concierge_message_rejects_bad_identity_before_command(self):
        wrong = {
            "concierge": {"id": "master", "service_id": bridge.CLONE_SERVICE_ID},
            "master_concierge_connected": False,
        }
        with patch.object(bridge, "_request", return_value=wrong) as request:
            with self.assertRaises(RuntimeError):
                bridge._call_tool("concierge_message", {"message": "Do work"})
        self.assertEqual(request.call_count, 1)

    def test_completion_ledger_is_in_read_document_allowlist(self):
        tools = bridge._tools()
        reader = next(item for item in tools if item["name"] == "read_site_document")
        self.assertIn("completion_ledger", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_build_plan", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_runtime_manifest", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_bundle_verifier", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_bundle_builder", reader["inputSchema"]["properties"]["document_key"]["enum"])
        names = {item["name"] for item in tools}
        self.assertTrue({"program_source_inventory", "read_program_source", "review_program_project", "propose_program_changes", "submit_program_change_proposal", "qualification_campaign_preflight", "runtime_surface_inventory"}.issubset(names))

    def test_qualification_preflight_checks_clone_identity_before_read(self):
        report = {"case_count": 100, "gate": "blocked", "execution_authorized": False}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, report]) as request:
            result = bridge._call_tool("qualification_campaign_preflight", {})
        self.assertEqual(result["structuredContent"], report)
        self.assertEqual(request.call_args_list[0].args[0], "/api/clone-interface/status")
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/internal-testing/qualification")

    def test_runtime_surface_inventory_checks_clone_identity_and_reads_clone_endpoint(self):
        report = {"counts": {"routes": 10, "database_tables": 8, "worker_surfaces": 4}}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, report]) as request:
            result = bridge._call_tool("runtime_surface_inventory", {})
        self.assertEqual(result["structuredContent"], report)
        self.assertEqual(request.call_args_list[0].args[0], "/api/clone-interface/status")
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/internal-testing/surface-inventory")

    def test_durable_program_proposal_tool_uses_agent_access_after_clone_check(self):
        changes = [{"path": "src/example.py", "content": "value = 2"}]
        expected = {"persistence": {"status": "blocked", "persisted": False}}
        facade = type("Facade", (), {
            "submit_program_change_proposal": lambda self, submitted: expected
        })()
        with (
            patch.object(bridge, "_request", return_value=GOOD_STATUS) as request,
            patch("internal_test_access.create_agent_access", return_value=facade) as create_access,
        ):
            result = bridge._call_tool("submit_program_change_proposal", {"changes": changes})
        self.assertEqual(result["structuredContent"], expected)
        request.assert_called_once_with("/api/clone-interface/status")
        create_access.assert_called_once_with("greenco-clone-mcp-bridge")

    def test_clone_internal_test_status_verifies_identity_before_read(self):
        payload = {"clone_id": bridge.CLONE_ID, "master_included": False, "tester_count": 12}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("clone_internal_test_status", {})
        self.assertEqual(result["structuredContent"], payload)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/internal-testing")

    def test_clone_agent_tests_use_clone_only_post_endpoint(self):
        payload = {"clone_id": bridge.CLONE_ID, "master_included": False, "passed": True}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("run_clone_agent_tests", {})
        self.assertEqual(result["structuredContent"], payload)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/internal-testing/run-agent-tests")
        self.assertEqual(request.call_args_list[1].args[1], "POST")

    def test_clone_protected_diagnostics_use_clone_only_post_endpoint(self):
        payload = {"clone_id": bridge.CLONE_ID, "master_included": False, "passed": True}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("run_clone_protected_diagnostics", {})
        self.assertEqual(result["structuredContent"], payload)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/internal-testing/run-protected-diagnostics")
        self.assertEqual(request.call_args_list[1].args[1], "POST")

    def test_clone_offline_tests_use_clone_only_post_endpoint(self):
        payload = {"clone_id": bridge.CLONE_ID, "master_included": False, "passed": True}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("run_clone_offline_tests", {})
        self.assertEqual(result["structuredContent"], payload)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/internal-testing/run-offline")
        self.assertEqual(request.call_args_list[1].args[1], "POST")

    def test_operating_log_inventory_verifies_clone_before_read(self):
        inventory = {"master_included": False, "systems": []}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, inventory]) as request:
            result = bridge._call_tool("operating_log_inventory", {})
        self.assertEqual(result["structuredContent"], inventory)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/operating-logs")

    def test_read_operating_log_is_bounded_and_clone_scoped(self):
        page = {"system_id": "greenco-librarian", "events": [], "master_included": False}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, page]) as request:
            result = bridge._call_tool("read_operating_log", {
                "system_id": "greenco-librarian", "limit": 5
            })
        self.assertEqual(result["structuredContent"], page)
        self.assertIn("system_id=greenco-librarian", request.call_args_list[1].args[0])
        with patch.object(bridge, "_request") as request:
            with self.assertRaisesRegex(ValueError, "allowlist"):
                bridge._call_tool("read_operating_log", {"system_id": "greenco-master-concierge"})
        request.assert_not_called()
        for legacy_id in ("greenco-master-control", "greenco-coordination-ai"):
            with patch.object(bridge, "_request") as request:
                with self.assertRaisesRegex(ValueError, "allowlist"):
                    bridge._call_tool("read_operating_log", {"system_id": legacy_id})
                request.assert_not_called()

    def test_read_operating_log_rejects_excessive_limit(self):
        with patch.object(bridge, "_request") as request:
            with self.assertRaisesRegex(ValueError, "1 to 5"):
                bridge._call_tool("read_operating_log", {
                    "system_id": "greenco-librarian", "limit": 1000
                })
        request.assert_not_called()

    def test_message_length_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "1 to 1,200"):
            bridge._call_tool("concierge_message", {"message": "x" * 1201})

    def test_program_workbench_tools_are_advertised(self):
        tools = bridge._tools()
        names = {item["name"] for item in tools}
        self.assertTrue({"program_source_inventory", "read_program_source", "review_program_project", "propose_program_changes"}.issubset(names))
        reader = next(item for item in tools if item["name"] == "read_site_document")
        self.assertIn("clone_build_plan", reader["inputSchema"]["properties"]["document_key"]["enum"])

    def test_program_source_inventory_checks_clone_identity(self):
        expected = {"file_count": 2, "files": [], "repository_mutated": False}
        with patch.object(bridge, "_request", return_value=GOOD_STATUS), patch(
            "greenco_program_workbench.inventory", return_value=expected
        ) as inventory:
            result = bridge._call_tool("program_source_inventory", {})
        self.assertEqual(result["structuredContent"], expected)
        inventory.assert_called_once_with("greenco-clone-mcp-bridge")

    def test_program_source_reader_checks_clone_identity(self):
        expected = {"path": "app.py", "content": "print('ok')", "access": "read_only"}
        with patch.object(bridge, "_request", return_value=GOOD_STATUS), patch(
            "greenco_program_workbench.read_source", return_value=expected
        ) as reader:
            result = bridge._call_tool("read_program_source", {"path": "app.py"})
        self.assertEqual(result["structuredContent"], expected)
        reader.assert_called_once_with("greenco-clone-mcp-bridge", "app.py")

    def test_program_source_tools_reject_master_identity(self):
        wrong = {
            "concierge": {"id": "master", "service_id": bridge.CLONE_SERVICE_ID},
            "master_concierge_connected": False,
        }
        with patch.object(bridge, "_request", return_value=wrong), patch(
            "greenco_program_workbench.inventory"
        ) as inventory:
            with self.assertRaises(RuntimeError):
                bridge._call_tool("program_source_inventory", {})
        inventory.assert_not_called()

    def test_change_proposal_is_non_mutating(self):
        expected = {"status": "proposal_only", "repository_mutated": False, "committed": False}
        changes = [{"path": "app.py", "content": "x"}]
        with patch.object(bridge, "_request", return_value=GOOD_STATUS), patch(
            "greenco_program_workbench.propose_changes", return_value=expected
        ) as proposer:
            result = bridge._call_tool("propose_program_changes", {"changes": changes})
        self.assertEqual(result["structuredContent"], expected)
        proposer.assert_called_once_with("greenco-clone-mcp-bridge", changes)

    def test_portable_bundle_verifier_is_advertised_and_clone_gated(self):
        tools = bridge._tools()
        self.assertIn("verify_clone_bundle", {item["name"] for item in tools})
        expected = {"integrity_passed": True, "release_ready": False, "network_accessed": False}
        with patch.object(bridge, "_request", return_value=GOOD_STATUS), patch(
            "scripts.verify_clone_bundle.verify_bundle", return_value=expected
        ) as verifier:
            result = bridge._call_tool("verify_clone_bundle", {})
        self.assertEqual(result["structuredContent"], expected)
        verifier.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
