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

    def test_message_clone_agent_routes_only_after_clone_identity_check(self):
        expected = {"status": "delivered", "reply": "specialist reply", "master_routed": False}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, expected]) as request:
            result = bridge._call_tool("message_clone_agent", {
                "recipient": "greenco-reasoning-core", "message": "Analyze this"
            })
        self.assertEqual(result["structuredContent"], expected)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/agents/message")
        self.assertEqual(request.call_args_list[1].args[1], "POST")
        self.assertEqual(request.call_args_list[1].args[2]["recipient"], "greenco-reasoning-core")

    def test_message_clone_agent_rejects_bad_clone_before_delivery(self):
        wrong = {"concierge": {"id": "master", "service_id": bridge.CLONE_SERVICE_ID},
                 "master_concierge_connected": False}
        with patch.object(bridge, "_request", return_value=wrong) as request:
            with self.assertRaises(RuntimeError):
                bridge._call_tool("message_clone_agent", {
                    "recipient": "greenco-reasoning-core", "message": "Analyze this"
                })
        request.assert_called_once()

    def test_completion_ledger_is_in_read_document_allowlist(self):
        tools = bridge._tools()
        reader = next(item for item in tools if item["name"] == "read_site_document")
        self.assertIn("completion_ledger", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_build_plan", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_runtime_manifest", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_bundle_verifier", reader["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertIn("clone_bundle_builder", reader["inputSchema"]["properties"]["document_key"]["enum"])
        names = {item["name"] for item in tools}
        self.assertTrue({"program_source_inventory", "read_program_source", "review_program_project", "propose_program_changes"}.issubset(names))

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
        page = {"system_id": "greenco-filing-system-clone", "events": [], "master_included": False}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, page]) as request:
            result = bridge._call_tool("read_operating_log", {
                "system_id": "greenco-filing-system-clone", "limit": 5
            })
        self.assertEqual(result["structuredContent"], page)
        self.assertIn("system_id=greenco-filing-system-clone", request.call_args_list[1].args[0])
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
                    "system_id": "greenco-filing-system-clone", "limit": 1000
                })
        request.assert_not_called()

    def test_clone_http_client_rejects_redirects(self):
        redirect_handler = bridge._NoRedirect()
        with self.assertRaisesRegex(RuntimeError, "redirect"):
            redirect_handler.redirect_request(
                None, None, 302, "Found", {}, "https://master.example.com/mcp"
            )

    def test_clone_http_client_rejects_short_interface_token_before_network(self):
        with patch.dict("os.environ", {"GREENCO_CLONE_INTERFACE_TOKEN": "short"}):
            with self.assertRaisesRegex(RuntimeError, "32 characters"):
                bridge._request("/api/clone-interface/status")

    def test_mcp_handler_rejects_short_bridge_token(self):
        class FakeHandler:
            headers = {"Authorization": "Bearer short"}
            def secure_transport_request(self):
                return True
            def json_response(self, status, body):
                self.response = (status, body)
        handler = FakeHandler()
        with patch.dict("os.environ", {"GREENCO_MCP_BRIDGE_TOKEN": "short"}):
            bridge.handle(handler)
        self.assertEqual(handler.response[0], 401)

    def test_jsonrpc_initialize_handshake(self):
        class FakeHandler:
            headers = {"Authorization": "Bearer " + "b" * 40}
            def secure_transport_request(self):
                return True
            def read_json(self, limit):
                return {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
            def json_response(self, status, body):
                self.response = (status, body)
        handler = FakeHandler()
        with patch.dict("os.environ", {"GREENCO_MCP_BRIDGE_TOKEN": "b" * 40}), patch.object(bridge, "_audit"):
            bridge.handle(handler)
        status, body = handler.response
        self.assertEqual(status, 200)
        self.assertEqual(body["jsonrpc"], "2.0")
        self.assertEqual(body["result"]["serverInfo"]["name"], "greenco-clone-concierge")

    def test_jsonrpc_tools_list_exposes_clone_tools(self):
        class FakeHandler:
            headers = {"Authorization": "Bearer " + "b" * 40}
            def secure_transport_request(self):
                return True
            def read_json(self, limit):
                return {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
            def json_response(self, status, body):
                self.response = (status, body)
        handler = FakeHandler()
        with patch.dict("os.environ", {"GREENCO_MCP_BRIDGE_TOKEN": "b" * 40}), patch.object(bridge, "_audit"):
            bridge.handle(handler)
        status, body = handler.response
        self.assertEqual(status, 200)
        names = {item["name"] for item in body["result"]["tools"]}
        self.assertIn("concierge_message", names)
        self.assertIn("read_operating_log", names)
        self.assertNotIn("master_concierge_command", names)

    def test_jsonrpc_tools_call_runs_clone_status(self):
        class FakeHandler:
            headers = {"Authorization": "Bearer " + "b" * 40}
            def secure_transport_request(self):
                return True
            def read_json(self, limit):
                return {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                        "params": {"name": "clone_status", "arguments": {}}}
            def json_response(self, status, body):
                self.response = (status, body)
        handler = FakeHandler()
        with patch.dict("os.environ", {"GREENCO_MCP_BRIDGE_TOKEN": "b" * 40}), patch.object(bridge, "_audit"), patch.object(bridge, "_request", return_value=GOOD_STATUS):
            bridge.handle(handler)
        status, body = handler.response
        self.assertEqual(status, 200)
        self.assertEqual(body["result"]["structuredContent"], GOOD_STATUS)

    def test_jsonrpc_rejects_insecure_transport(self):
        class FakeHandler:
            headers = {"Authorization": "Bearer " + "b" * 40}
            def secure_transport_request(self):
                return False
            def json_response(self, status, body):
                self.response = (status, body)
        handler = FakeHandler()
        with patch.dict("os.environ", {"GREENCO_MCP_BRIDGE_TOKEN": "b" * 40}), patch.object(bridge, "_audit"):
            bridge.handle(handler)
        self.assertEqual(handler.response[0], 403)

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
