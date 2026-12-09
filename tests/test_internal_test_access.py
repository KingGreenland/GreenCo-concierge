import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

import internal_test_access as access
import greenco_operational_log


class SharedAgentTestAccessTests(unittest.TestCase):
    def test_service_is_available_with_explicit_non_privileged_boundary(self):
        result = access.service_capabilities()
        self.assertTrue(result["available_to_active_agents"])
        self.assertTrue(result["agent_identity_is_attribution_not_authorization"])
        self.assertIn("protected_database_queries", result["unavailable_capabilities"])
        self.assertEqual(len(result["capabilities"]), len(set(result["capabilities"])))
        self.assertFalse(result["network_accessed"])
        self.assertFalse(result["database_accessed"])

    def test_any_valid_agent_can_read_shared_component_registry(self):
        result = access.list_components("greenco-network-monitor")
        self.assertEqual(result["access"], "read_only")
        self.assertGreaterEqual(len(result["components"]), 15)
        self.assertEqual(result["registry_errors"], [])
        result["components"][0]["safe_tests"].append("unsafe_profile")
        fresh = access.list_components("greenco-network-monitor")
        self.assertNotIn("unsafe_profile", fresh["components"][0]["safe_tests"])

    def test_agent_cannot_elevate_to_protected_or_execution_profiles(self):
        result = access.plan_agent_tests("greenco-evolver", "matrix_database")
        self.assertEqual(result["allowed_modes"], ["static", "synthetic"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["elevation_possible_from_agent_api"])

    def test_unknown_component_is_blocked(self):
        result = access.plan_agent_tests("greenco-librarian", "not-a-component")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["allowed_modes"], [])

    def test_invalid_agent_identity_is_rejected(self):
        with self.assertRaises(access.AgentTestAccessError):
            access.list_components("../owner")

    def test_shared_offline_suite_reports_attribution_and_no_side_effects(self):
        root = Path(__file__).resolve().parents[1]
        result = access.run_shared_offline_suite("greenco-program-creation-ai", root)
        self.assertIn("requested_by_agent", result)
        self.assertEqual(result["status"], "passed", result["tests"])
        self.assertFalse(result["safety"]["network_accessed"])
        self.assertFalse(result["safety"]["database_accessed"])
        self.assertFalse(result["safety"]["matrix_changed"])
        self.assertFalse(result["execution_authorized"])

    def test_evolver_adapter_uses_shared_service_and_disclaims_live_verification(self):
        root = Path(__file__).resolve().parents[1]
        result = access.evolver_test_snapshot(root)
        self.assertEqual(result["service_version"], access.VERSION)
        self.assertFalse(result["deployment_verified"])
        self.assertFalse(result["protected_runtime_verified"])

    def test_agent_source_access_is_limited_to_repository_root(self):
        with self.assertRaises(access.AgentTestAccessError):
            access.run_shared_offline_suite("greenco-librarian", Path("/tmp"))

    def test_agent_can_read_inventory_and_safety_invariants(self):
        root = Path(__file__).resolve().parents[1]
        result = access.assess_source_inventory("greenco-network-monitor", root)
        self.assertEqual(result["access"], "read_only")
        invariants = access.read_safety_invariants("greenco-network-monitor", root)
        self.assertFalse(invariants["internet_egress_opened"])
        self.assertFalse(invariants["production_matrix_write_performed"])

    def test_each_agent_gets_an_independent_facade(self):
        evolver = access.create_agent_access("greenco-program-evolution-ai")
        librarian = access.create_agent_access("greenco-librarian")
        self.assertIsNot(evolver, librarian)
        self.assertEqual(evolver.agent_id, "greenco-program-evolution-ai")
        self.assertEqual(librarian.agent_id, "greenco-librarian")
        self.assertEqual(evolver.list_components()["requester"], evolver.agent_id)
        self.assertEqual(librarian.plan_tests("matrix_database")["requester"], librarian.agent_id)

    def test_loaded_modules_receive_their_own_operating_log(self):
        root = Path(__file__).resolve().parents[1]
        module = SimpleNamespace(__file__=str(root / "sample_module.py"))
        with tempfile.TemporaryDirectory() as directory, patch.object(
            greenco_operational_log, "_LOCAL_LOG_ROOT", Path(directory)
        ), patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-not-clone"}, clear=True):
            bound = access.bind_loaded_modules({"sample_module": module}, root)
            events = module.operational_log.read()
        self.assertEqual(bound, ["sample_module"])
        self.assertEqual(module.operational_log.system_id, "greenco-module-sample_module")
        self.assertEqual(module.internal_test_access.agent_id, "greenco-module-sample_module")
        self.assertEqual(events[0]["event_type"], "module.bound")


    def test_agent_facade_runs_only_its_own_profile_contract(self):
        facade = access.AgentTestAccess("greenco-program-creation-ai")
        expected = {
            "ai_id": "greenco-program-creation-ai",
            "profile": "program_creation",
            "passed": True,
            "detail": "Program plan is review-only.",
            "evidence": {"execution_enabled": False},
        }
        with (
            patch("greenco_agent_profile_checks.run_profile_check", return_value=expected) as run_profile,
            patch.object(facade, "record_operational_event") as record,
        ):
            result = facade.run_agent_profile_check()
        run_profile.assert_called_once_with("greenco-program-creation-ai")
        self.assertEqual(result, expected)
        record.assert_called_once()
        self.assertEqual(record.call_args.args[0], "agent_profile_contract.completed")
        self.assertEqual(record.call_args.kwargs["severity"], "info")

    def test_agent_facade_records_failed_profile_contract(self):
        facade = access.AgentTestAccess("greenco-fix-coding-ai")
        failed = {
            "ai_id": "greenco-fix-coding-ai", "profile": "fix_coding",
            "passed": False, "detail": "Syntax defect not detected.", "evidence": {},
        }
        with (
            patch("greenco_agent_profile_checks.run_profile_check", return_value=failed),
            patch.object(facade, "record_operational_event") as record,
        ):
            result = facade.run_agent_profile_check()
        self.assertFalse(result["passed"])
        self.assertEqual(record.call_args.kwargs["severity"], "error")

    def test_each_agent_facade_is_scoped_to_its_own_operating_log(self):
        evolver = access.create_agent_access("greenco-program-evolution-ai")
        librarian = access.create_agent_access("greenco-librarian")
        self.assertEqual(evolver.operational_log.system_id, evolver.agent_id)
        self.assertEqual(librarian.operational_log.system_id, librarian.agent_id)
        self.assertIsNot(evolver.operational_log, librarian.operational_log)

    def test_evolver_snapshot_is_scoped_to_evolver_facade(self):
        root = Path(__file__).resolve().parents[1]
        evolver = access.create_agent_access("greenco-program-evolution-ai")
        librarian = access.create_agent_access("greenco-librarian")
        result = evolver.evolver_test_snapshot(root)
        self.assertEqual(result["service_version"], access.VERSION)
        self.assertFalse(result["deployment_verified"])
        with self.assertRaises(access.AgentTestAccessError):
            librarian.evolver_test_snapshot(root)

    def test_loaded_modules_receive_distinct_facades_only_from_trusted_tree(self):
        from types import SimpleNamespace
        root = Path(__file__).resolve().parents[1]
        inside_a = SimpleNamespace(__file__=str(root / "internal_test_access.py"))
        inside_b = SimpleNamespace(__file__=str(root / "internal_test_system.py"))
        outside = SimpleNamespace(__file__="/tmp/not-a-greenco-module.py")
        bound = access.bind_loaded_modules(
            {"agent_a": inside_a, "agent_b": inside_b, "external": outside}, root
        )
        self.assertEqual(bound, ["agent_a", "agent_b"])
        self.assertIsNot(inside_a.internal_test_access, inside_b.internal_test_access)
        self.assertEqual(inside_a.internal_test_access.agent_id, "greenco-module-agent_a")
        self.assertFalse(hasattr(outside, "internal_test_access"))

    def test_each_agent_can_record_its_own_test_run_evidence(self):
        agent = access.create_agent_access("greenco-program-creation-ai")
        expected = {"recorded": True, "durable": False, "persistence": "local_ephemeral_hash_chained"}
        with patch("internal_test_result_ledger.record_test_run", return_value=expected) as record:
            result = agent.record_test_run("agent_suite", {"status": "passed"})
        self.assertEqual(result, expected)
        record.assert_called_once_with(
            "agent_suite", {"status": "passed"}, context=None,
            system_id="greenco-program-creation-ai",
        )

    def test_agents_receive_program_workbench_access(self):
        agent = access.create_agent_access("greenco-program-creation-ai")
        caps = agent.program_workbench_capabilities()
        self.assertEqual(caps["scope"], "clone_repository_only")
        self.assertIn("allowlisted_source_read", caps["available"])
        self.assertIn("repository_write", caps["not_available"])
        inventory = agent.program_source_inventory(Path(__file__).resolve().parents[1])
        self.assertGreater(inventory["file_count"], 0)
        source = agent.read_program_source("greenco_program_workbench.py", Path(__file__).resolve().parents[1])
        self.assertIn("Clone-only source inspection", source["content"])
        review = agent.review_program_project([
            {"path": "src/sample.py", "source": "def value():\n    return 7\n"}
        ])
        self.assertEqual(review["requested_by_agent"], agent.agent_id)
        self.assertFalse(review["execution_performed"])

    def test_agents_can_submit_program_proposals_through_owner_approval_gate(self):
        agent = access.create_agent_access("greenco-program-creation-ai")
        proposal = {
            "proposal_id": "00000000-0000-4000-8000-000000000002",
            "status": "proposal_only",
            "files": [{"path": "src/sample.py", "proposed_sha256": "b" * 64}],
            "unified_diff": "--- a/src/sample.py\n+++ b/src/sample.py\n",
        }
        blocked = {
            "status": "blocked",
            "reason": "clone_database_write_gate_closed",
            "persisted": False,
            "source_mutated": False,
        }
        with (
            patch("greenco_program_workbench.propose_changes", return_value=proposal),
            patch("greenco_program_proposal_store.persist_proposal", return_value=blocked) as persist,
            patch.object(access, "_record_agent_event") as record,
        ):
            result = agent.submit_program_change_proposal([
                {"path": "src/sample.py", "content": "def value():\n    return 7\n"}
            ])
        self.assertEqual(result["persistence"], blocked)
        persist.assert_called_once_with(proposal, agent.agent_id)
        self.assertFalse(result["persistence"]["persisted"])
        record.assert_called_once()

    def test_clone_agents_can_verify_portable_bundle_integrity(self):
        agent = access.create_agent_access("greenco-program-evolution-ai")
        report = agent.verify_portable_bundle(Path(__file__).resolve().parents[1])
        self.assertTrue(report["integrity_passed"], report["errors"])
        self.assertFalse(report["release_ready"])
        self.assertFalse(report["project_code_executed"])

    def test_service_capabilities_advertise_engineering_and_bundle_tools(self):
        capabilities = access.service_capabilities()
        self.assertIn("program_source_inventory", capabilities["capabilities"])
        self.assertIn("append_only_test_run_evidence_index", capabilities["capabilities"])
        self.assertIn("portable_bundle_integrity_verification", capabilities["capabilities"])
        self.assertIn("owner_approval_gated_durable_program_proposal_submission", capabilities["capabilities"])
        self.assertIn("qualification_campaign_preflight", capabilities["capabilities"])
        self.assertEqual(capabilities["durable_proposal_persistence"], "clone_database_write_gate_required")
        self.assertIn("repository_write", capabilities["unavailable_capabilities"])
        self.assertTrue(capabilities["agent_identity_is_attribution_not_authorization"])

    def test_agent_operating_logs_stay_local_until_clone_database_isolation_is_verified(self):
        import greenco_operational_log
        with tempfile.TemporaryDirectory() as directory, patch.object(
            greenco_operational_log, "_LOCAL_LOG_ROOT", Path(directory)
        ), patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-not-clone",
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True), patch.object(greenco_operational_log.database, "connection") as database_write:
            agent = access.create_agent_access("greenco-program-creation-ai")
            recorded = agent.record_operational_event(
                "program_workbench.test_event",
                severity="warning",
                metadata={"path": "src/example.py"},
            )
            events = agent.read_own_operating_log()
        self.assertTrue(recorded["recorded"])
        self.assertFalse(recorded["durable"])
        self.assertEqual(recorded["sink"], "local_file")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["system_id"], agent.agent_id)
        self.assertEqual(events[0]["severity"], "warning")
        database_write.assert_not_called()

    def test_operational_log_database_write_requires_exact_clone_and_isolation_flag(self):
        import greenco_operational_log
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": greenco_operational_log.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
        }, clear=True), patch.object(
            greenco_operational_log, "record_event",
            return_value={"recorded": True, "durable": True},
        ) as database_write:
            agent = access.create_agent_access("greenco-program-creation-ai")
            result = agent.record_operational_event("program_workbench.approved_log")
        self.assertTrue(result["durable"])
        database_write.assert_called_once()


if __name__ == "__main__":
    unittest.main()
