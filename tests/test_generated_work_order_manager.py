import unittest
from examples.generated_programs.greenco_work_order_manager.v1 import WorkOrderManager, WorkOrderError

class WorkOrderManagerV1Tests(unittest.TestCase):
    def setUp(self):
        self.manager = WorkOrderManager()

    def tearDown(self):
        self.manager.close()

    def test_create_assign_transition_and_history(self):
        order = self.manager.create("Repair conveyor", "Inspect belt alignment.", priority="high", actor="tester")
        self.assertEqual(order["status"], "new")
        self.assertEqual(order["priority"], "high")
        assigned = self.manager.assign(order["id"], "maintenance-team", actor="owner")
        self.assertEqual(assigned["assignee"], "maintenance-team")
        accepted = self.manager.transition(order["id"], "accepted", actor="coordinator")
        self.assertEqual(accepted["status"], "accepted")
        active = self.manager.transition(order["id"], "in_progress", actor="worker")
        self.assertEqual(active["status"], "in_progress")
        history = self.manager.history(order["id"])
        self.assertEqual([item["action"] for item in history],
                         ["created", "assigned", "status_changed", "status_changed"])
        self.assertEqual(history[-1]["to_status"], "in_progress")

    def test_idempotency_key_prevents_duplicate_creation(self):
        first = self.manager.create("Inspect pump", "Check pressure.", request_key="ticket-100")
        second = self.manager.create("Different title", "Retry payload.", request_key="ticket-100")
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.manager.list_orders()), 1)
        self.assertEqual(len(self.manager.history(first["id"])), 1)

    def test_invalid_transition_does_not_change_record_or_history(self):
        order = self.manager.create("Inspect motor", "Check vibration.")
        before = self.manager.history(order["id"])
        with self.assertRaises(WorkOrderError):
            self.manager.transition(order["id"], "completed")
        self.assertEqual(self.manager.get(order["id"])["status"], "new")
        self.assertEqual(self.manager.history(order["id"]), before)

    def test_terminal_status_cannot_be_reopened(self):
        order = self.manager.create("Replace filter", "Use correct part.")
        self.manager.transition(order["id"], "in_progress")
        self.manager.transition(order["id"], "completed")
        with self.assertRaises(WorkOrderError):
            self.manager.transition(order["id"], "in_progress")

    def test_validates_inputs_and_priority(self):
        for args in (("", "desc"), ("title", "")):
            with self.subTest(args=args), self.assertRaises(WorkOrderError):
                self.manager.create(*args)
        with self.assertRaises(WorkOrderError):
            self.manager.create("Title", "Description", priority="emergency")

    def test_rejects_unhashable_priority_status_and_filter(self):
        with self.assertRaises(WorkOrderError):
            self.manager.create("Title", "Description", priority=[])
        order = self.manager.create("Filter test", "Description")
        with self.assertRaises(WorkOrderError):
            self.manager.transition(order["id"], [])
        with self.assertRaises(WorkOrderError):
            self.manager.list_orders(status=[])

    def test_list_filters(self):
        a = self.manager.create("A", "Alpha")
        self.manager.create("B", "Beta")
        self.manager.assign(a["id"], "team-a")
        self.assertEqual([x["id"] for x in self.manager.list_orders(assignee="team-a")], [a["id"]])
        self.assertEqual(len(self.manager.list_orders(status="new")), 2)

    def test_foreign_key_and_history_is_scoped(self):
        order = self.manager.create("Audit", "Check event isolation.")
        with self.assertRaises(WorkOrderError):
            self.manager.history("missing-order")
        self.assertEqual(len(self.manager.history(order["id"])), 1)

if __name__ == "__main__":
    unittest.main()
