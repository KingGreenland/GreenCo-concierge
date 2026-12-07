import unittest

import internal_test_simulator as simulator


class InternalTestSimulatorTests(unittest.TestCase):
    def test_all_fake_adapter_contracts_pass(self):
        report = simulator.run_contract_suite()
        self.assertEqual(report["status"], "passed", report["tests"])
        self.assertEqual(report["summary"]["failed"], 0)
        self.assertGreaterEqual(report["summary"]["tests_run"], 7)
        self.assertTrue(all(value is False for value in report["safety"].values()))

    def test_capacity_governor_enforces_concurrency_and_queue_limits(self):
        governor = simulator.FakeCapacityGovernor(max_concurrent=2, max_queued=1)
        self.assertEqual(governor.submit("a"), "running")
        self.assertEqual(governor.submit("b"), "running")
        self.assertEqual(governor.submit("c"), "queued")
        self.assertEqual(governor.submit("d"), "rejected_capacity_limit")
        self.assertEqual(governor.complete("a"), "c")
        self.assertEqual(len(governor.active), 2)
        self.assertEqual(governor.queue, [])

    def test_matrix_write_is_never_authorized(self):
        authority = simulator.FakeAuthority()
        with self.assertRaises(PermissionError):
            authority.matrix_write({"should": "not persist"})
        self.assertEqual(authority.matrix_writes, 0)

    def test_sandbox_gate_never_executes_code(self):
        authority = simulator.FakeAuthority()
        result = authority.sandbox_execute(
            "artifact", owner_approved=True, isolation_verified=True,
        )
        self.assertEqual(result["status"], "ready_for_owner_review")
        self.assertFalse(result["executed"])
        self.assertEqual(authority.sandbox_executions, 0)

    def test_wrong_worker_cannot_complete_or_fail_a_lease(self):
        queue = simulator.FakeWorkOrderQueue()
        job, _ = queue.enqueue("idempotency", "test")
        queue.claim(job["work_order_id"], "worker-a")
        self.assertFalse(queue.complete(job["work_order_id"], "worker-b", {"verified": True}))
        self.assertEqual(queue.fail(job["work_order_id"], "worker-b"), "lease_rejected")


if __name__ == "__main__":
    unittest.main()
