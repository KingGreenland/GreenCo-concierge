import threading
import unittest
from unittest.mock import patch

from greenco_agent_tester import (
    BUSY, DEGRADED, OFFLINE, READY, AgentTester, AgentTesterError,
    create_agent_tester, run_tester_batch, SERVICE_TESTER_PROFILES,
)


class IndependentAgentTesterTests(unittest.TestCase):
    def test_all_registered_service_ai_profiles_have_independent_resources(self):
        testers = [create_agent_tester(ai_id) for ai_id in SERVICE_TESTER_PROFILES]
        self.assertEqual(len(testers), 13)
        self.assertEqual(len({id(tester) for tester in testers}), len(testers))
        self.assertEqual(len({id(tester._run_lock) for tester in testers}), len(testers))
        self.assertEqual(len({id(tester._history) for tester in testers}), len(testers))
        self.assertEqual(len({id(tester._checks) for tester in testers}), len(testers))
        for tester in testers:
            self.assertEqual(tester.ai_id, tester.status()["ai_id"])
            self.assertEqual(tester.state, READY)

    def test_batch_run_can_skip_repeated_global_overlay_synchronization(self):
        tester = create_agent_tester("greenco-program-evolution-ai")
        with patch("greenco_system_maintenance.synchronize_registered_testers") as synchronize:
            result = tester.run(synchronize=False)
        synchronize.assert_not_called()
        self.assertTrue(result["accepted"])
        self.assertEqual(result["failed"], 0)

    def test_required_service_agents_receive_distinct_instances(self):
        ids = (
            "greenco-program-evolution-ai",
            "greenco-fix-coding-ai",
            "greenco-program-creation-ai",
            "greenco-filing-system-clone",
            "greenco-concierge-evolution-test",
            "greenco-clone-control",
        )
        testers = [create_agent_tester(ai_id) for ai_id in ids]
        self.assertEqual(len({id(tester) for tester in testers}), len(ids))
        self.assertEqual([tester.state for tester in testers], [READY] * len(ids))
        for tester, ai_id in zip(testers, ids):
            self.assertEqual(tester.ai_id, ai_id)
            self.assertTrue(tester.run()["accepted"])

    def test_state_and_history_are_not_shared(self):
        first = create_agent_tester("greenco-filing-system-clone")
        second = create_agent_tester("greenco-fix-coding-ai")
        first.set_offline("maintenance")
        self.assertEqual(first.state, OFFLINE)
        self.assertEqual(second.state, READY)
        self.assertEqual(first.history(), [])
        self.assertEqual(second.history(), [])

    def test_failed_check_marks_only_own_tester_degraded(self):
        first = create_agent_tester("greenco-program-creation-ai")
        second = create_agent_tester("greenco-filing-system-clone")
        first.register_check("known_failure", lambda context: False)
        report = first.run()
        self.assertEqual(report["state"], DEGRADED)
        self.assertEqual(second.state, READY)

    def test_exception_text_is_not_exposed(self):
        tester = create_agent_tester("greenco-fix-coding-ai")
        tester.register_check("raises", lambda context: (_ for _ in ()).throw(RuntimeError("secret")))
        report = tester.run()
        self.assertEqual(report["results"][-1]["status"], "error")
        self.assertEqual(report["results"][-1]["detail"], "RuntimeError")
        self.assertNotIn("secret", str(report))

    def test_duplicate_check_rejected(self):
        tester = create_agent_tester("greenco-filing-system-clone")
        with self.assertRaises(AgentTesterError):
            tester.register_check("tester_identity", lambda context: True)

    def test_returned_reports_cannot_mutate_private_history(self):
        tester = create_agent_tester("greenco-filing-system-clone")
        report = tester.run()
        report["results"][0]["status"] = "tampered"
        history = tester.history()
        self.assertEqual(history[0]["results"][0]["status"], "passed")
        history[0]["results"][0]["status"] = "tampered_again"
        self.assertEqual(tester.history()[0]["results"][0]["status"], "passed")
        status = tester.status()
        status["last_run"]["results"][0]["status"] = "tampered_status"
        self.assertEqual(tester.status()["last_run"]["results"][0]["status"], "passed")

    def test_agent_tester_writes_to_its_own_operating_stream(self):
        import greenco_agent_tester
        tester = create_agent_tester("greenco-filing-system-clone")
        with patch.object(greenco_agent_tester.operational_log, "record_event") as record:
            report = tester.run()
        self.assertTrue(report["accepted"])
        agent_calls = [call for call in record.call_args_list
                       if call.args[0] == "greenco-filing-system-clone"]
        recorded = [call.args[1] for call in agent_calls]
        self.assertIn("agent_test.requested", recorded)
        self.assertIn("agent_test.completed", recorded)

    def test_busy_state_is_local_to_each_instance(self):
        tester = create_agent_tester("greenco-program-evolution-ai")
        other = create_agent_tester("greenco-concierge-evolution-test")
        entered = threading.Event()
        release = threading.Event()

        def wait_check(context):
            entered.set()
            release.wait(2)
            return True

        tester.register_check("wait", wait_check)
        thread = threading.Thread(target=tester.run)
        thread.start()
        self.assertTrue(entered.wait(1))
        self.assertEqual(tester.state, BUSY)
        self.assertEqual(other.state, READY)
        release.set()
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(tester.state, READY)


    def test_clone_service_tester_roster_has_thirteen_clone_roles_and_excludes_master_routes(self):
        from greenco_agent_tester import SERVICE_TESTER_PROFILES
        self.assertEqual(len(SERVICE_TESTER_PROFILES), 13)
        self.assertNotIn("greenco-master-control", SERVICE_TESTER_PROFILES)
        self.assertNotIn("greenco-master-concierge", SERVICE_TESTER_PROFILES)
        self.assertNotIn("greenco-coordination-ai", SERVICE_TESTER_PROFILES)
        expected = {
            "greenco-program-evolution-ai",
            "greenco-fix-coding-ai",
            "greenco-program-creation-ai",
            "greenco-filing-system-clone",
            "greenco-concierge-evolution-test",
            "greenco-conversation-ai",
            "greenco-reasoning-core",
            "greenco-conversation-blend",
            "greenco-clone-control",
            "greenco-creator-agent",
            "greenco-video-evolution-ai",
            "greenco-integration-deployment-ai",
            "greenco-knowledge-research-worker",
        }
        self.assertEqual(set(SERVICE_TESTER_PROFILES), expected)


    def test_batch_runs_all_thirteen_independent_testers_without_external_or_database_work(self):
        testers = {ai_id: create_agent_tester(ai_id) for ai_id in SERVICE_TESTER_PROFILES}
        for ai_id, tester in testers.items():
            tester.register_check("synthetic_component_probe", lambda context, expected=ai_id: context["ai_id"] == expected)
        with patch("greenco_system_maintenance.synchronize_registered_testers") as synchronize:
            report = run_tester_batch(testers, {"service_id": "clone-test"})
        synchronize.assert_not_called()
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["tester_count"], 13)
        self.assertEqual(report["passed"], 13)
        self.assertEqual(report["failed"], 0)
        self.assertFalse(report["network_accessed"])
        self.assertFalse(report["database_writes_performed"])
        self.assertTrue(all(tester.status()["history_count"] == 1 for tester in testers.values()))

    def test_batch_marks_degraded_when_one_agent_check_fails(self):
        testers = {
            "agent-a": create_agent_tester("greenco-program-evolution-ai"),
            "agent-b": create_agent_tester("greenco-filing-system-clone"),
        }
        testers["agent-a"].register_check("pass", lambda _context: True)
        testers["agent-b"].register_check("fail", lambda _context: False)
        report = run_tester_batch(testers)
        self.assertEqual(report["status"], "degraded")
        self.assertEqual(report["passed"], 1)
        self.assertEqual(report["failed"], 1)


if __name__ == "__main__":
    unittest.main()
