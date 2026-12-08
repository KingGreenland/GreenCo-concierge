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

    def test_clone_internal_test_status_verifies_identity_before_read(self):
        payload = {"clone_id": bridge.CLONE_ID, "master_included": False, "tester_count": 11}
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
                bridge._call_tool("read_operating_log", {"system_id": "greenco-master-control"})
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

    def test_master_bound_streams_are_not_allowlisted(self):
        self.assertNotIn("greenco-master-control", bridge.CLONE_LOG_IDS)
        self.assertNotIn("greenco-coordination-ai", bridge.CLONE_LOG_IDS)
        self.assertEqual(len(bridge.CLONE_LOG_IDS), 13)

    def test_read_log_schema_uses_only_clone_owned_streams(self):
        tool = next(item for item in bridge._tools() if item["name"] == "read_operating_log")
        allowed = tool["inputSchema"]["properties"]["system_id"]["enum"]
        self.assertEqual(set(allowed), set(bridge.CLONE_LOG_IDS))
        self.assertNotIn("greenco-master-control", allowed)
        self.assertNotIn("greenco-coordination-ai", allowed)

    def test_master_bound_log_reads_are_rejected_before_network_access(self):
        for system_id in ("greenco-master-control", "greenco-coordination-ai"):
            with self.subTest(system_id=system_id):
                with patch.object(bridge, "_request") as request:
                    with self.assertRaisesRegex(ValueError, "allowlist"):
                        bridge._call_tool("read_operating_log", {"system_id": system_id})
                    request.assert_not_called()

    def test_agent_communication_capabilities_are_clone_verified(self):
        payload = {
            "scope": "clone_owned_agents_only",
            "agents": [{"agent_id": agent_id} for agent_id in sorted(__import__("greenco_agent_communication").CLONE_AGENT_IDS)],
        }
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("agent_communication_capabilities", {})
        self.assertEqual(result["structuredContent"], payload)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/communication/capabilities")

    def test_agent_communication_capabilities_reject_master_identity(self):
        payload = {
            "scope": "clone_owned_agents_only",
            "agents": [{"agent_id": "greenco-master-control"}] + [{"agent_id": agent_id} for agent_id in sorted(__import__("greenco_agent_communication").CLONE_AGENT_IDS - {"greenco-librarian"})],
        }
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]):
            with self.assertRaisesRegex(RuntimeError, "Master-bound"):
                bridge._call_tool("agent_communication_capabilities", {})

    def test_writing_language_workflows_is_an_approved_read_document(self):
        tool = next(item for item in bridge._tools() if item["name"] == "read_site_document")
        self.assertIn("writing_language_workflows", tool["inputSchema"]["properties"]["document_key"]["enum"])

    def test_generate_agent_writing_requires_both_explicit_approvals(self):
        with patch.object(bridge, "_request") as request:
            with self.assertRaises(PermissionError):
                bridge._call_tool("generate_agent_writing", {
                    "agent_id": "greenco-librarian", "operation": "draft",
                    "content": "Public copy.", "data_sensitivity": "public",
                    "provider_processing_approved": True, "model_usage_cost_approved": False,
                })
            request.assert_not_called()

    def test_generate_agent_writing_rejects_master_and_sensitive_content(self):
        for args in [
            {"agent_id": "greenco-master-control", "operation": "draft", "content": "Public copy.",
             "data_sensitivity": "public", "provider_processing_approved": True, "model_usage_cost_approved": True},
            {"agent_id": "greenco-librarian", "operation": "draft", "content": "Private record.",
             "data_sensitivity": "sensitive", "provider_processing_approved": True, "model_usage_cost_approved": True},
        ]:
            with self.subTest(args=args):
                with patch.object(bridge, "_request") as request:
                    with self.assertRaises((ValueError, PermissionError)):
                        bridge._call_tool("generate_agent_writing", args)
                    request.assert_not_called()

    def test_generate_agent_writing_posts_only_after_clone_identity_check(self):
        args = {
            "agent_id": "greenco-librarian", "operation": "summarize",
            "content": "Public project notes.", "data_sensitivity": "public",
            "provider_processing_approved": True, "model_usage_cost_approved": True,
        }
        payload = {"output": "A concise summary.", "persisted": False}
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("generate_agent_writing", args)
        self.assertEqual(result["structuredContent"], payload)
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/writing/generate")
        self.assertEqual(request.call_args_list[1].kwargs["method"], "POST")

    def test_generate_agent_writing_tool_schema_is_public_only_and_consent_gated(self):
        tool = next(item for item in bridge._tools() if item["name"] == "generate_agent_writing")
        props = tool["inputSchema"]["properties"]
        self.assertEqual(props["data_sensitivity"]["enum"], ["public"])
        self.assertIs(props["provider_processing_approved"]["const"], True)
        self.assertIs(props["model_usage_cost_approved"]["const"], True)

    def test_read_language_catalog_returns_bounded_human_locale_pages(self):
        with patch.object(bridge, "_request", return_value=GOOD_STATUS):
            result = bridge._call_tool("read_language_catalog", {"group": "human", "offset": 0, "limit": 10})
        payload = result["structuredContent"]
        self.assertEqual(payload["total_count"], 29)
        self.assertEqual(len(payload["packages"]), 10)
        self.assertEqual(payload["status"], "draft_only_not_released")
        self.assertEqual(payload["next_offset"], 10)
        self.assertFalse(payload["runtime_fluency_proven"])

    def test_read_language_catalog_returns_technical_profiles(self):
        with patch.object(bridge, "_request", return_value=GOOD_STATUS):
            result = bridge._call_tool("read_language_catalog", {"group": "technical", "offset": 0, "limit": 10})
        payload = result["structuredContent"]
        self.assertEqual(payload["total_count"], 7)
        self.assertEqual(len(payload["packages"]), 7)
        self.assertIsNone(payload["next_offset"])

    def test_read_language_catalog_rejects_oversized_page(self):
        with self.assertRaisesRegex(ValueError, "limit"):
            with patch.object(bridge, "_request", return_value=GOOD_STATUS):
                bridge._call_tool("read_language_catalog", {"group": "human", "offset": 0, "limit": 11})

    def test_language_foundation_documents_are_approved_for_reading(self):
        tool = next(item for item in bridge._tools() if item["name"] == "read_site_document")
        allowed = tool["inputSchema"]["properties"]["document_key"]["enum"]
        for key in ("human_language_foundations", "programming_language_foundations",
                    "technical_writing_style_guide", "language_acceptance_tests"):
            self.assertIn(key, allowed)

    def test_master_specific_documents_are_not_allowlisted(self):
        tool = next(item for item in bridge._tools() if item["name"] == "read_site_document")
        allowed = set(tool["inputSchema"]["properties"]["document_key"]["enum"])
        self.assertEqual(allowed, {"clone_interface", "completion_ledger", "virtual_acceptance", "homepage", "writing_language_workflows", "human_language_foundations", "programming_language_foundations", "technical_writing_style_guide", "language_acceptance_tests"})

    def test_library_reads_verify_live_clone_identity_before_access(self):
        with patch.object(bridge, "_request", return_value={
            "concierge": {"id": "greenco-master-control", "service_id": "srv-master"},
            "master_concierge_connected": False,
        }) as request:
            with self.assertRaisesRegex(RuntimeError, "Clone identity"):
                bridge._call_tool("read_language_catalog", {"group": "human"})
            request.assert_called_once_with("/api/clone-interface/status")

    def test_writing_workflow_document_can_be_read_after_clone_verification(self):
        with patch.object(bridge, "_request", return_value=GOOD_STATUS):
            result = bridge._call_tool("read_site_document", {"document_key": "writing_language_workflows"})
        self.assertIn("Translation safeguards", result["structuredContent"]["content"])



    def test_clone_matrix_status_verifies_owner_record_and_clone_identity(self):
        payload = {
            "clone_id": bridge.CLONE_ID,
            "service_id": bridge.CLONE_SERVICE_ID,
            "master_concierge_connected": False,
            "owner_verified": True,
            "matrix": {"ownership": {
                "owner_service_id": bridge.CLONE_SERVICE_ID,
                "owner_id": bridge.CLONE_ID,
                "owner_label": "GreenCo Clone Concierge",
            }},
        }
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("clone_matrix_status", {})
        self.assertTrue(result["structuredContent"]["owner_verified"])
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/matrix/status")

    def test_clone_matrix_status_rejects_unverified_owner(self):
        payload = {
            "clone_id": bridge.CLONE_ID,
            "service_id": bridge.CLONE_SERVICE_ID,
            "master_concierge_connected": False,
            "owner_verified": False,
            "matrix": {"ownership": {"owner_service_id": "srv-master", "owner_id": "greenco-master-control"}},
        }
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]):
            with self.assertRaisesRegex(RuntimeError, "not yet verified"):
                bridge._call_tool("clone_matrix_status", {})


    def test_clone_matrix_ownership_claim_is_explicit_and_idempotent(self):
        payload = {
            "clone_id": bridge.CLONE_ID,
            "service_id": bridge.CLONE_SERVICE_ID,
            "master_concierge_connected": False,
            "owner_verified": True,
            "matrix": {"ownership": {
                "owner_service_id": bridge.CLONE_SERVICE_ID,
                "owner_id": bridge.CLONE_ID,
            }},
        }
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]) as request:
            result = bridge._call_tool("claim_clone_matrix_ownership", {})
        self.assertTrue(result["structuredContent"]["owner_verified"])
        self.assertEqual(request.call_args_list[1].args[0], "/api/clone-interface/matrix/claim")
        self.assertEqual(request.call_args_list[1].args[1], "POST")
        self.assertEqual(request.call_args_list[1].args[2], {})

    def test_clone_matrix_ownership_claim_rejects_master_owner(self):
        payload = {
            "clone_id": bridge.CLONE_ID,
            "service_id": bridge.CLONE_SERVICE_ID,
            "master_concierge_connected": False,
            "owner_verified": False,
            "matrix": {"ownership": {
                "owner_service_id": "srv-dc83l9tg1s2s738k9cfg",
                "owner_id": "greenco-master-control",
            }},
        }
        with patch.object(bridge, "_request", side_effect=[GOOD_STATUS, payload]):
            with self.assertRaisesRegex(RuntimeError, "claim was not accepted"):
                bridge._call_tool("claim_clone_matrix_ownership", {})

if __name__ == "__main__":
    unittest.main()
