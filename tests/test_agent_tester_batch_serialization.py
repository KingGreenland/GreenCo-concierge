import threading
import time
import unittest
from unittest.mock import patch

import greenco_agent_tester


class FakeTester:
    def __init__(self, tracker=None):
        self.tracker = tracker

    def run(self, context=None, *, synchronize=True):
        if self.tracker is not None:
            with self.tracker["lock"]:
                self.tracker["active"] += 1
                self.tracker["maximum"] = max(self.tracker["maximum"], self.tracker["active"])
            time.sleep(0.03)
            with self.tracker["lock"]:
                self.tracker["active"] -= 1
        return {"accepted": True, "state": "ready", "passed": 3, "failed": 0}


class AgentTesterBatchSerializationTests(unittest.TestCase):
    def test_concurrent_acceptance_batches_are_serialized(self):
        tracker = {"lock": threading.Lock(), "active": 0, "maximum": 0}
        barrier = threading.Barrier(3)
        results = []

        def run_batch():
            barrier.wait()
            results.append(greenco_agent_tester.run_tester_batch({
                "greenco-agent": FakeTester(tracker),
            }))

        first = threading.Thread(target=run_batch)
        second = threading.Thread(target=run_batch)
        first.start()
        second.start()
        barrier.wait()
        first.join(timeout=2)
        second.join(timeout=2)

        self.assertFalse(first.is_alive())
        self.assertFalse(second.is_alive())
        self.assertEqual(len(results), 2)
        self.assertEqual(tracker["maximum"], 1)
        self.assertTrue(all(result["status"] == "passed" for result in results))

    def test_batch_can_synchronize_once_inside_the_batch_lock(self):
        synchronization = [{"ai_id": "greenco-agent", "state": "ready"}]
        with patch(
            "greenco_system_maintenance.synchronize_registered_testers",
            return_value=synchronization,
        ) as sync:
            result = greenco_agent_tester.run_tester_batch(
                {"greenco-agent": FakeTester()},
                synchronize=True,
            )

        sync.assert_called_once_with()
        self.assertEqual(result["synchronization"], synchronization)
        self.assertEqual(result["status"], "passed")


if __name__ == "__main__":
    unittest.main()
